import streamlit as st
import pandas as pd
import tweepy
import praw
import wikipedia
from datasets import load_dataset
from huggingface_hub import list_datasets
import requests
import os
import subprocess

# Conditional import for YouTube (to avoid errors if not installed)
try:
    from googleapiclient.discovery import build
    YOUTUBE_AVAILABLE = True
except ImportError:
    YOUTUBE_AVAILABLE = False
    build = None

# ✅ Page setup
st.set_page_config(page_title="Social & Public Data Collector", page_icon="🌍", layout="wide")
st.title("🌍 Social Media & Public Dataset Collector")
st.write("Collect data from popular social media and public dataset sources easily!")

# ✅ Select Source Type
source = st.selectbox("Select Data Source", [
    "🐦 Twitter (X)",
    "📺 YouTube",
    "👾 Reddit",
    "📚 Wikipedia",
    "📊 Kaggle Datasets",
    "🤗 Hugging Face Datasets",
    "💻 GitHub Repositories"
])

# ------------------------------------------------------------------
# 🐦 Twitter Collector
# ------------------------------------------------------------------
if source == "🐦 Twitter (X)":
    st.subheader("🐦 Twitter Data Collector")
    bearer_token = st.text_input("Enter Twitter Bearer Token:", type="password")
    query = st.text_input("Enter Search Keyword or Hashtag:")
    limit = st.slider("Number of Tweets", 10, 100, 20)

    if st.button("Fetch Twitter Data"):
        if not bearer_token or not query:
            st.warning("Please enter Bearer Token and Query!")
        else:
            try:
                client = tweepy.Client(bearer_token=bearer_token)
                tweets = client.search_recent_tweets(
                    query=query,
                    max_results=limit,
                    tweet_fields=["text", "created_at", "author_id"]
                )

                if not tweets.data:
                    st.warning("No tweets found!")
                else:
                    data = [
                        {"Tweet": t.text, "Author ID": t.author_id, "Created At": t.created_at}
                        for t in tweets.data
                    ]
                    df = pd.DataFrame(data)
                    st.dataframe(df)
                    csv = df.to_csv(index=False).encode('utf-8')
                    st.download_button("⬇️ Download CSV", csv, "twitter_data.csv", "text/csv")
            except tweepy.TweepyException as e:
                st.error(f"❌ Twitter API Error: {e}")
            except Exception as e:
                st.error(f"❌ Error fetching tweets: {e}")

# ------------------------------------------------------------------
# 📺 YouTube Collector
# ------------------------------------------------------------------
elif source == "📺 YouTube":
    if not YOUTUBE_AVAILABLE:
        st.error("❌ YouTube API client not available. Install with: pip install google-api-python-client")
    else:
        st.subheader("📺 YouTube Data Collector")
        api_key = st.text_input("Enter YouTube API Key:", type="password")
        search_query = st.text_input("Enter Search Keyword:")
        max_results = st.slider("Number of Videos", 5, 50, 10)

        if st.button("Fetch YouTube Data"):
            if not api_key or not search_query:
                st.warning("Please enter API Key and Search Query!")
            else:
                try:
                    youtube = build("youtube", "v3", developerKey=api_key)
                    request = youtube.search().list(q=search_query, part="snippet", maxResults=max_results)
                    response = request.execute()

                    data = [
                        {
                            "Title": item["snippet"]["title"],
                            "Channel": item["snippet"]["channelTitle"],
                            "Published": item["snippet"]["publishedAt"]
                        }
                        for item in response["items"]
                    ]
                    df = pd.DataFrame(data)
                    st.dataframe(df)
                    csv = df.to_csv(index=False).encode('utf-8')
                    st.download_button("⬇️ Download CSV", csv, "youtube_data.csv", "text/csv")
                except Exception as e:
                    st.error(f"❌ Error fetching YouTube data: {e}")

# ------------------------------------------------------------------
# 👾 Reddit Collector
# ------------------------------------------------------------------
elif source == "👾 Reddit":
    st.subheader("👾 Reddit Data Collector")
    client_id = st.text_input("Client ID:", type="password")
    client_secret = st.text_input("Client Secret:", type="password")
    user_agent = st.text_input("User Agent (e.g., myapp:1.0):")
    subreddit_name = st.text_input("Enter Subreddit Name:")
    limit = st.slider("Number of Posts", 10, 100, 20)

    if st.button("Fetch Reddit Data"):
        if not all([client_id, client_secret, user_agent, subreddit_name]):
            st.warning("Please enter all Reddit credentials and subreddit name!")
        else:
            try:
                reddit = praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)
                subreddit = reddit.subreddit(subreddit_name)
                posts = [
                    {"Title": post.title, "Score": post.score, "URL": post.url}
                    for post in subreddit.hot(limit=limit)
                ]
                df = pd.DataFrame(posts)
                st.dataframe(df)
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button("⬇️ Download CSV", csv, "reddit_data.csv", "text/csv")
            except praw.exceptions.RedditAPIException as e:
                st.error(f"❌ Reddit API Error: {e}")
            except Exception as e:
                st.error(f"❌ Error fetching Reddit data: {e}")

# ------------------------------------------------------------------
# 📚 Wikipedia Collector
# ------------------------------------------------------------------
elif source == "📚 Wikipedia":
    st.subheader("📚 Wikipedia Data Collector")
    query = st.text_input("Enter Topic:")
    if st.button("Fetch Wikipedia Data"):
        if not query:
            st.warning("Please enter a topic!")
        else:
            try:
                content = wikipedia.summary(query, sentences=10)
                st.text_area("Wikipedia Summary", content, height=300)
                df = pd.DataFrame([[query, content]], columns=["Topic", "Summary"])
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button("⬇️ Download CSV", csv, "wikipedia_data.csv", "text/csv")
            except wikipedia.exceptions.DisambiguationError as e:
                st.error(f"❌ Ambiguous topic. Suggestions: {', '.join(e.options[:5])}")
            except wikipedia.exceptions.PageError:
                st.error("❌ Page not found!")
            except Exception as e:
                st.error(f"❌ Error: {e}")

# ------------------------------------------------------------------
# 📊 Kaggle Datasets Collector
# ------------------------------------------------------------------
elif source == "📊 Kaggle Datasets":
    st.subheader("📊 Kaggle Datasets Collector")
    st.info("⚠️ Make sure you have Kaggle API configured with `kaggle.json` in ~/.kaggle/")
    dataset_name = st.text_input("Enter Kaggle Dataset (e.g., zynicide/wine-reviews):")
    if st.button("Download Kaggle Dataset"):
        if not dataset_name:
            st.warning("Please enter a dataset name!")
        else:
            try:
                result = subprocess.run(
                    ["kaggle", "datasets", "download", "-d", dataset_name],
                    check=True,
                    capture_output=True,
                    text=True
                )
                st.success("✅ Dataset downloaded successfully! (check your current folder for the .zip file)")
                if result.stdout:
                    st.info(result.stdout)
            except subprocess.CalledProcessError as e:
                st.error(f"❌ Kaggle command failed: {e.stderr}")
            except FileNotFoundError:
                st.error("❌ Kaggle CLI not found. Install with: pip install kaggle")
            except Exception as e:
                st.error(f"❌ Error downloading dataset: {e}")

# ------------------------------------------------------------------
# 🤗 Hugging Face Datasets Collector
# ------------------------------------------------------------------
elif source == "🤗 Hugging Face Datasets":
    st.subheader("🤗 Hugging Face Public Dataset Collector")
    dataset_name = st.text_input("Enter Dataset Name (e.g., imdb, glue, wikipedia):")

    if st.button("List Top Datasets"):
        try:
            datasets = list(list_datasets(limit=10))
            st.write("### Top 10 Hugging Face Datasets:")
            for d in datasets:
                st.write(f"- **{d.id}** (Downloads: {d.downloads or 'N/A'})")
        except Exception as e:
            st.error(f"❌ Error fetching datasets: {e}")

    if dataset_name and st.button("Load Dataset"):
        try:
            dataset = load_dataset(dataset_name)
            st.write("Dataset loaded successfully!")
            # Display a preview of the first split
            if len(dataset) > 0:
                first_split = next(iter(dataset))
                st.write(f"Preview of '{first_split}' split (first 5 rows):")
                st.dataframe(dataset[first_split].head())
            else:
                st.write(dataset)
        except Exception as e:
            st.error(f"❌ Error loading dataset: {e}")

# ------------------------------------------------------------------
# 💻 GitHub Repositories Collector
# ------------------------------------------------------------------
elif source == "💻 GitHub Repositories":
    st.subheader("💻 GitHub Repositories Collector")
    user = st.text_input("Enter GitHub Username:")
    if st.button("Fetch Repositories"):
        if not user:
            st.warning("Please enter a GitHub username!")
        else:
            try:
                url = f"https://api.github.com/users/{user}/repos"
                response = requests.get(url)
                response.raise_for_status()  # Raise if HTTP error
                data = response.json()

                if isinstance(data, dict) and "message" in data:
                    st.error(f"GitHub Error: {data['message']}")
                else:
                    df = pd.DataFrame([
                        {"Repo Name": r["name"], "Stars": r["stargazers_count"], "Language": r["language"]}
                        for r in data[:50]  # Limit to 50 to avoid overload
                    ])
                    st.dataframe(df)
                    csv = df.to_csv(index=False).encode('utf-8')
                    st.download_button("⬇️ Download CSV", csv, "github_data.csv", "text/csv")
            except requests.exceptions.RequestException as e:
                st.error(f"❌ HTTP Error: {e}")
            except Exception as e:
                st.error(f"❌ Error fetching GitHub data: {e}")