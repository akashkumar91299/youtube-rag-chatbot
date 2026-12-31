import os
import re
import requests
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

load_dotenv()


def extract_video_id(youtube_url: str) -> str:
    patterns = [
        r"(?:v=)([a-zA-Z0-9_-]{11})",
        r"(?:youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([a-zA-Z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([a-zA-Z0-9_-]{11})",
    ]

    for pattern in patterns:
        match = re.search(pattern, youtube_url)
        if match:
            return match.group(1)

    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", youtube_url.strip()):
        return youtube_url.strip()

    raise ValueError("Invalid YouTube URL or video ID.")


def fetch_transcript_supadata(youtube_url: str, api_key: str) -> str:
    response = requests.get(
        "https://api.supadata.ai/v1/transcript",
        headers={"x-api-key": api_key},
        params={"url": youtube_url, "text": "true"},
        timeout=30,
    )

    if response.status_code == 202:
        raise ValueError(
            "This video has no existing captions and is still being transcribed. Try again shortly."
        )

    if not response.ok:
        raise ValueError(
            f"Transcript API error ({response.status_code}): {response.text}"
        )

    data = response.json()
    content = data.get("content", "")

    if isinstance(content, list):
        transcript = " ".join(
            item.get("text", "") for item in content if isinstance(item, dict)
        )
    else:
        transcript = str(content)

    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    return transcript.strip()


def fetch_transcript(youtube_url: str) -> str:
    video_id = extract_video_id(youtube_url)
    supadata_key = os.getenv("SUPADATA_API_KEY")

    # Uses Supadata when configured (for Streamlit Cloud); falls back locally
    if supadata_key:
        return fetch_transcript_supadata(
            f"https://www.youtube.com/watch?v={video_id}",
            supadata_key,
        )

    try:
        transcript_list = (
            YouTubeTranscriptApi()
            .fetch(video_id, languages=["en", "hi"])
            .to_raw_data()
        )
        transcript = " ".join(chunk["text"] for chunk in transcript_list)

        if not transcript.strip():
            raise ValueError("Transcript is empty.")

        return transcript
    except TranscriptsDisabled:
        raise ValueError("Transcripts are disabled for this YouTube video.")
    except NoTranscriptFound:
        raise ValueError("No transcript was found for this YouTube video.")
    except Exception as e:
        raise ValueError(f"Unable to fetch transcript: {str(e)}")