# Import necessary libraries
import streamlit as st           
import pandas as pd             
import numpy as np              

# Configure the Streamlit app's layout and title
st.set_page_config(page_title="Anime Recommender", layout="wide")

# Load and preprocess the anime dataset
@st.cache_data  # Caches the function so data is loaded only once unless the file changes
def load_data():
    df = pd.read_csv("anime.csv")  # Load the dataset
    # Remove rows with missing genre, type, rating, episodes, or members
    df = df.dropna(subset=["genre", "type", "rating", "episodes", "members"])
    # Convert 'episodes' to numeric; invalid entries will become NaN
    df["episodes"] = pd.to_numeric(df["episodes"], errors='coerce')
    # Drop rows with invalid (non-numeric) episodes
    df = df.dropna(subset=["episodes"])
    return df

# Load the cleaned dataset into memory
anime_df = load_data()

# Extract a sorted list of all unique genres from the dataset
def extract_unique_genres(df):
    all_genres = set()  # Use a set to avoid duplicates
    for g in df['genre'].dropna().astype(str):  # Iterate over genre strings
        for piece in g.split(','):  # Split genres separated by commas
            all_genres.add(piece.strip())  # Remove spaces and add to set
    return sorted(all_genres)  # Return sorted list for UI display

# Main logic to recommend anime based on user preferences
def get_anime_recommendations(df, preferred_genres, preferred_type, episode_range, min_rating, top_k):
    filtered = df.copy()  # Work on a copy of the dataset

    # Filter by minimum rating
    if min_rating > 0.0:
        filtered = filtered[filtered['rating'] >= min_rating]

    # Filter by anime type (TV, Movie, etc.)
    if preferred_type != "Any":
        filtered = filtered[filtered['type'] == preferred_type]

    # Filter by episode count range
    if episode_range != "Any":
        if episode_range == '1-12':
            filtered = filtered[filtered['episodes'] <= 12]
        elif episode_range == '13-26':
            filtered = filtered[(filtered['episodes'] >= 13) & (filtered['episodes'] <= 26)]
        elif episode_range == '27-50':
            filtered = filtered[(filtered['episodes'] >= 27) & (filtered['episodes'] <= 50)]
        elif episode_range == '51+':
            filtered = filtered[filtered['episodes'] >= 51]

    # Filter by genre: at least one match with selected genres
    if preferred_genres:
        def has_match(genres_str):
            anime_genres = [x.strip() for x in str(genres_str).split(',')]
            return any(g in anime_genres for g in preferred_genres)
        filtered = filtered[filtered['genre'].apply(has_match)]

    # If no anime matches after filtering, return empty list
    if filtered.empty:
        return []

    # Score each anime to rank recommendations
    def calculate_score(anime):
        score = 0
        # Add points for genre overlap
        if preferred_genres:
            anime_genres = [x.strip() for x in str(anime['genre']).split(',')]
            score += len(set(preferred_genres) & set(anime_genres)) * 10
        # Add points if type matches exactly
        if anime['type'] == preferred_type:
            score += 15
        # Add points based on how much rating exceeds min_rating
        if anime['rating'] >= min_rating:
            score += (anime['rating'] - min_rating) * 2
        # Add points based on popularity (log scale to normalize large numbers)
        score += min(np.log10(anime['members'] + 1), 6)
        return score

    # Apply score calculation to all filtered anime
    filtered['score'] = filtered.apply(calculate_score, axis=1)
    # Sort anime by score and get top_k results
    top_recommendations = filtered.sort_values(by='score', ascending=False).head(top_k)
    return top_recommendations

# -------------------- Streamlit Web UI -------------------- #

# App title and description
st.title("🎌 Anime Recommendation System")
st.markdown("Discover your next favorite anime based on your preferences")

# Sidebar section for input filters
st.sidebar.header("🔎 Filter Your Preferences")

# Genre selection (multiple allowed)
genres = extract_unique_genres(anime_df)
selected_genres = st.sidebar.multiselect("Preferred Genres", genres)

# Type selection (TV, Movie, OVA, etc.)
types = ['Any'] + sorted(anime_df['type'].dropna().unique())
selected_type = st.sidebar.selectbox("Anime Type", types)

# Episode range selection
episode_ranges = ['Any', '1-12', '13-26', '27-50', '51+']
selected_episode_range = st.sidebar.selectbox("Number of Episodes", episode_ranges)

# Minimum rating slider (0.0 to 10.0)
min_rating = st.sidebar.slider("Minimum Rating", 0.0, 10.0, 7.0, 0.1)

# Number of recommendations to show
top_k = st.sidebar.slider("Number of Recommendations", 1, 20, 10)

# Button to trigger recommendation logic
if st.sidebar.button("🎬 Recommend"):
    # Call the recommendation function with user inputs
    results = get_anime_recommendations(
        anime_df,
        preferred_genres=selected_genres,
        preferred_type=selected_type,
        episode_range=selected_episode_range,
        min_rating=min_rating,
        top_k=top_k
    )

    # Display results if found
    st.subheader("✨ Recommended Anime")
    if results is not None and len(results) > 0:
        for idx, row in results.iterrows():
            st.markdown(f"### {row['name']}")  # Anime title
            st.markdown(f"**Genres:** {row['genre']}")  # Genres
            st.markdown(f"**Type:** {row['type']}")  # Type
            st.markdown(f"**Episodes:** {int(row['episodes'])}  |  **Rating:** {row['rating']} ⭐")  # Episodes and rating
            st.markdown("---")  # Divider
    else:
        # Show error and tips if no matches found
        st.error("😕 No anime found that match your filters.\n\nTry changing genres, type, episode count, or lower the minimum rating.")
        st.info("🔁 **Tips:**\n- Select fewer genres\n- Lower the minimum rating\n- Change type to 'Any'\n- Increase episode range")
else:
    # Initial message when app loads
    st.info("Set your preferences on the sidebar and click **Recommend**.")
