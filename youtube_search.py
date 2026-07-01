import os
from youtube_transcript_api import YouTubeTranscriptApi
from dotenv import load_dotenv
from googleapiclient.discovery import build

# Load the API key from .env
load_dotenv()
api_key = os.getenv("YOUTUBE_API_KEY")

# Connect to YouTube
youtube = build("youtube", "v3", developerKey=api_key)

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

if __name__ == "__main__":
    query = "Diptyque Fleur de Peau review"
    results = search_videos(query)

    for video in results:
        print(f"{video['title']} — {video['channel']}")
        print(f"https://youtube.com/watch?v={video['video_id']}")
        print()

    # Grab comments from the first video found
    first_video_id = results[0]["video_id"]
    print("---- Comments on first video ----")
    comments = get_comments(first_video_id)
    for c in comments[:5]:
        print("-", c)
        print()

    print("---- Transcript snippet ----")
    transcript_text = get_transcript(first_video_id)
    print(transcript_text[:500])  # just the first 500 characters for now
    