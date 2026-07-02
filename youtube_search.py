import os
from dotenv import load_dotenv
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
import anthropic

# Load API keys from .env
load_dotenv()
api_key = os.getenv("YOUTUBE_API_KEY")
anthropic_key = os.getenv("ANTHROPIC_API_KEY")

# Connect to YouTube and Claude
youtube = build("youtube", "v3", developerKey=api_key)
client = anthropic.Anthropic(api_key=anthropic_key)


def search_videos(query, max_results=5):
    request = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        maxResults=max_results
    )
    response = request.execute()

    videos = []
    for item in response["items"]:
        videos.append({
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "video_id": item["id"]["videoId"]
        })
    return videos


def get_comments(video_id, max_results=20):
    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        maxResults=max_results,
        order="relevance"
    )
    response = request.execute()

    comments = []
    for item in response["items"]:
        comment = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
        comments.append(comment)
    return comments


def get_transcript(video_id):
    try:
        ytt_api = YouTubeTranscriptApi()
        fetched = ytt_api.fetch(video_id)
        text = " ".join([snippet.text for snippet in fetched])
        return text
    except Exception as e:
        return f"No transcript available: {e}"


def synthesize_reviews(product_name, comments, transcript_text):
    comments_block = "\n".join(f"- {c}" for c in comments)

    prompt = f"""You are analyzing real reviewer commentary and viewer comments about a product called "{product_name}".

REVIEWER'S TRANSCRIPT (what they said in their video):
{transcript_text[:2000]}

VIEWER COMMENTS:
{comments_block}

Synthesize this into three sections:

1. CONSENSUS: What most people agree on, regardless of individual differences.
2. WHERE OPINIONS DIVERGE: Do not just say "some people like it, some don't" — that is a lazy, useless answer. If reviewers give a reason for their different experience (skin type, weather, what they're comparing it to, etc.), group the disagreement by that reason. Only include this section if the data actually contains an explained divergence — don't invent a reason if there isn't one.
3. WHO IT'S GOOD FOR / NOT FOR: A practical, concrete takeaway.

Keep each section to 2-4 sentences. Reference real specifics from the data above rather than generic statements."""

    message = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}]
    )

    for block in message.content:
        if block.type == "text":
            return block.text
    return "No text response received"


if __name__ == "__main__":
    query = "Diptyque Fleur de Peau review"
    results = search_videos(query)

    for video in results:
        print(f"{video['title']} — {video['channel']}")
        print(f"https://youtube.com/watch?v={video['video_id']}")
        print()

    first_video_id = results[0]["video_id"]
    print("---- Comments on first video ----")
    comments = get_comments(first_video_id)
    for c in comments[:5]:
        print("-", c)
        print()

    print("---- Transcript snippet ----")
    transcript_text = get_transcript(first_video_id)
    print(transcript_text[:500])

    print()
    print("---- Synthesized summary ----")
    summary = synthesize_reviews(query, comments, transcript_text)
    print(summary)
    