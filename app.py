from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = Flask(__name__)
CORS(app)

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

APIFY_TOKEN = os.getenv("APIFY_TOKEN")


def scrape_instagram(username):
    try:
        run_url = f"https://api.apify.com/v2/acts/apify~instagram-profile-scraper/run-sync-get-dataset-items?token={APIFY_TOKEN}"

        payload = {
            "usernames": [username]
        }

        response = requests.post(run_url, json=payload, timeout=60)
        data = response.json()

        if not data or len(data) == 0:
            return {"error": "Profile not found"}

        p = data[0]

        captions = []
        hashtags = set()
        for post in p.get("latestPosts", [])[:10]:
            caption = post.get("caption", "")
            if caption:
                captions.append(caption[:300])
                for word in caption.split():
                    if word.startswith("#"):
                        hashtags.add(word)

        return {
            "username": p.get("username"),
            "full_name": p.get("fullName"),
            "bio": p.get("biography"),
            "followers": p.get("followersCount"),
            "following": p.get("followsCount"),
            "posts_count": p.get("postsCount"),
            "is_private": p.get("private"),
            "captions": captions[:5],
            "top_hashtags": list(hashtags)[:15],
        }

    except Exception as e:
        return {"error": str(e)}


@app.route("/scrape", methods=["POST"])
def scrape():
    data = request.json
    username = data.get("username", "").strip().lstrip("@")
    if not username:
        return jsonify({"error": "Username required"}), 400
    result = scrape_instagram(username)
    return jsonify(result)


@app.route("/roast", methods=["POST"])
def roast():
    data = request.json
    profile = data.get("profile", {})
    history = data.get("history", [])
    user_roast = data.get("user_roast", "")

    profile_summary = f"""
Instagram Profile of @{profile.get('username')}:
- Name: {profile.get('full_name')}
- Bio: {profile.get('bio')}
- Followers: {profile.get('followers')}
- Following: {profile.get('following')}
- Total Posts: {profile.get('posts_count')}
- Top Hashtags: {', '.join(profile.get('top_hashtags', []))}
- Recent Captions: {' | '.join(profile.get('captions', [])[:3])}
"""

    system_prompt = f"""You are a savage but hilarious roast battle comedian. You have secretly "hacked" into this person's Instagram and you know EVERYTHING about them.

Here is their Instagram data:
{profile_summary}

Rules:
- Roast them hard using SPECIFIC details from their profile (bio, captions, hashtags, follower count, etc.)
- Be funny and clever — like a stand-up comedian, not mean-spirited
- Reference actual things from their profile to make it feel personal and shocking
- Keep it to 2-3 punchy sentences
- No intro like "Oh wow" — just fire straight away
- Make the crowd laugh, not cry"""

    messages = [{"role": "system", "content": system_prompt}]
    for h in history:
        messages.append({"role": h["role"], "content": h["content"]})
    if user_roast:
        messages.append({"role": "user", "content": user_roast})

    if len(messages) == 1:
        messages.append({"role": "user", "content": "Roast me based on my Instagram profile. Go!"})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=1000,
        messages=messages
    )

    return jsonify({"roast": response.choices[0].message.content})


if __name__ == "__main__":
    app.run(port=5000, debug=True)