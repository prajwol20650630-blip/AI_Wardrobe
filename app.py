
import streamlit as st
import os
import uuid
from PIL import Image

from recognition import recognize_clothing
from database import (
    create_table,
    add_clothing,
    get_clothes,
    delete_clothing,
    update_clothing
)

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="AI Wardrobe",
    page_icon="👕",
    layout="wide"
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #f5eaff, #e9f3ff, #fff0f5);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #d9c7ff, #c9e5ff);
}

h1, h2, h3 {
    color: #49316f;
}

.stButton > button {
    background-color: #7651a8;
    color: white;
    border-radius: 12px;
    border: none;
    padding: 10px 20px;
}

.stButton > button:hover {
    background-color: #57377f;
    color: white;
}

[data-testid="stMetric"] {
    background-color: white;
    padding: 15px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------

FOLDER = "clothes"
os.makedirs(FOLDER, exist_ok=True)

create_table()

CATEGORIES = [
    "T-shirt",
    "Shirt",
    "Sweater",
    "Hoodie",
    "Jacket",
    "Denim Jacket",
    "Jeans",
    "Trousers",
    "Shorts",
    "Skirt",
    "Shoes",
    "Sneakers",
    "Boots",
    "Dress",
    "Other"
]

# ---------------- HELPER FUNCTIONS ----------------

def colour_score(colour1, colour2):
    c1 = str(colour1).lower()
    c2 = str(colour2).lower()

    neutral_colours = [
        "black", "white", "grey", "gray",
        "beige", "cream", "brown", "navy"
    ]

    # Same colour
    if c1 == c2:
        return 3

    # Neutral colours are usually easy to combine.
    if any(colour in c1 for colour in neutral_colours):
        return 2

    if any(colour in c2 for colour in neutral_colours):
        return 2

    matching_colours = {
        "blue": ["white", "beige", "grey", "gray", "black", "cream"],
        "red": ["black", "white", "blue", "grey", "gray"],
        "green": ["beige", "white", "black", "brown"],
        "yellow": ["blue", "white", "black", "grey", "gray"],
        "pink": ["white", "grey", "gray", "blue", "black"],
        "purple": ["white", "black", "grey", "gray", "beige"],
        "orange": ["blue", "white", "black"],
        "brown": ["cream", "white", "beige", "blue"]
    }

    for colour, matches in matching_colours.items():
        if colour in c1 and any(x in c2 for x in matches):
            return 3

        if colour in c2 and any(x in c1 for x in matches):
            return 3

    return 0


def style_score(style1, style2):
    s1 = str(style1).lower()
    s2 = str(style2).lower()

    if not s1 or not s2:
        return 1

    if s1 == s2:
        return 3

    style_groups = [
        ["casual", "streetwear", "sporty"],
        ["formal", "office", "business"],
        ["elegant", "party", "festive"],
        ["traditional", "ethnic"]
    ]

    for group in style_groups:
        if any(word in s1 for word in group):
            if any(word in s2 for word in group):
                return 2

    return 1


def outfit_score(top, bottom):
    colour_points = colour_score(top[3], bottom[3])
    style_points = style_score(top[4], bottom[4])

    return colour_points + style_points


def best_matching_item(base_item, candidates):
    if not candidates:
        return None

    ranked = sorted(
        candidates,
        key=lambda item: (
            colour_score(base_item[3], item[3])
            + style_score(base_item[4], item[4])
        ),
        reverse=True
    )

    best_item = ranked[0]

    # Do not add an item if it has a very poor match.
    score = (
        colour_score(base_item[3], best_item[3])
        + style_score(base_item[4], best_item[4])
    )

    if score < 2:
        return None

    return best_item


# ---------------- MAIN TITLE ----------------

st.title("👕 AI Wardrobe")
st.write("### Your Personal AI Clothing Assistant")
st.write(
    "Organise your clothes, correct clothing details "
    "and discover outfit combinations."
)

# ---------------- NAVIGATION ----------------

page = st.sidebar.radio(
    "🌸 Navigation",
    [
        "Home",
        "Add Clothes",
        "My Wardrobe",
        "AI Outfit Suggestions",
        "AI Search"
    ]
)

# ---------------- HOME ----------------

if page == "Home":

    st.header("Welcome to Your AI Wardrobe! ✨")

    clothes = get_clothes()

    st.write(
        "Your personal place to organise clothes "
        "and discover outfit ideas."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Clothing Items", len(clothes))

    with col2:
        st.metric(
            "Clothing Categories",
            len(set(item[2] for item in clothes))
        )

    st.subheader("What can you do?")

    st.info("📸 Add pictures of your clothes.")

    st.info("👔 View and manage your wardrobe.")

    st.info("✏️ Correct clothing names and categories.")

    st.info("✨ Get outfit suggestions using colour and style matching.")

    st.info("🔍 Search for clothes in your collection.")


# ---------------- ADD CLOTHES ----------------

elif page == "Add Clothes":

    st.header("📸 Add Clothes to Your Wardrobe")

    files = st.file_uploader(
        "Choose clothing pictures",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True
    )

    if st.button("Recognize and Save"):

        if not files:
            st.warning("Please upload some pictures first.")

        else:

            for file in files:

                try:
                    image = Image.open(file).convert("RGB")

                    with st.spinner("AI is recognizing your clothes..."):
                        result = recognize_clothing(image)

                    category = str(result.get("Category", "Other"))
                    colour = str(result.get("Colour", "Unknown"))
                    style = str(result.get("Style", "Unknown"))

                    filename = str(uuid.uuid4()) + ".jpg"
                    path = os.path.join(FOLDER, filename)

                    image.save(path, format="JPEG")

                    add_clothing(
                        filename,
                        category,
                        colour,
                        style
                    )

                    st.image(image, width=200)

                    st.write("Category:", category)
                    st.write("Colour:", colour)
                    st.write("Style:", style)

                    st.success("Clothing saved successfully!")

                except Exception as error:
                    st.error(f"Could not process this image: {error}")


# ---------------- MY WARDROBE ----------------

elif page == "My Wardrobe":

    st.header("👔 My Clothing Collection")

    clothes = get_clothes()

    if not clothes:

        st.info("Your wardrobe is empty. Add some clothes first.")

    else:

        st.write(f"Total items: {len(clothes)}")

        cols = st.columns(3)

        for i, item in enumerate(clothes):

            clothing_id, filename, category, colour, style, clothing_name = item

            path = os.path.join(FOLDER, filename)

            with cols[i % 3]:

                if os.path.exists(path):
                    st.image(path, use_container_width=True)

                st.subheader(clothing_name)

                st.write("Category:", category)
                st.write("Colour:", colour)
                st.write("Style:", style)

                with st.expander("✏️ Edit Clothing"):

                    new_name = st.text_input(
                        "Clothing name",
                        value=clothing_name or category,
                        key=f"name_{clothing_id}"
                    )

                    current_category = (
                        category if category in CATEGORIES else "Other"
                    )

                    new_category = st.selectbox(
                        "Correct category",
                        CATEGORIES,
                        index=CATEGORIES.index(current_category),
                        key=f"category_{clothing_id}"
                    )

                    if st.button(
                        "Save Changes",
                        key=f"save_{clothing_id}"
                    ):

                        if new_name.strip():

                            update_clothing(
                                clothing_id,
                                new_name.strip(),
                                new_category
                            )

                            st.success("Clothing updated!")
                            st.rerun()

                        else:
                            st.warning("Please enter a clothing name.")

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{clothing_id}"
                ):

                    if os.path.exists(path):
                        os.remove(path)

                    delete_clothing(clothing_id)

                    st.success("Clothing deleted!")
                    st.rerun()


# ---------------- AI OUTFIT SUGGESTIONS ----------------

elif page == "AI Outfit Suggestions":

    st.header("✨ AI Outfit Stylist")

    st.write(
        "Discover outfit combinations using your clothing "
        "colours and style information."
    )

    clothes = get_clothes()

    tops = [
        item for item in clothes
        if item[2] in [
            "T-shirt", "Shirt", "Sweater", "Hoodie"
        ]
    ]

    bottoms = [
        item for item in clothes
        if item[2] in [
            "Jeans", "Trousers", "Shorts", "Skirt"
        ]
    ]

    jackets = [
        item for item in clothes
        if item[2] in ["Jacket", "Denim Jacket"]
    ]

    shoes = [
        item for item in clothes
        if item[2] in ["Shoes", "Sneakers", "Boots"]
    ]

    if not tops or not bottoms:

        st.warning(
            "Please add at least one top and one bottom "
            "to get outfit suggestions."
        )

    else:

        occasion = st.selectbox(
            "Choose your outfit style",
            [
                "Any Style",
                "Casual",
                "Formal",
                "Sporty",
                "Party"
            ]
        )

        outfit_list = []

        for top in tops:

            for bottom in bottoms:

                score = outfit_score(top, bottom)

                # Give a small preference to the selected style.
                if occasion != "Any Style":

                    selected_style = occasion.lower()

                    combined_style = (
                        str(top[4]).lower() + " " +
                        str(bottom[4]).lower()
                    )

                    if selected_style in combined_style:
                        score += 3

                outfit_list.append({
                    "top": top,
                    "bottom": bottom,
                    "score": score
                })

        outfit_list.sort(
            key=lambda outfit: outfit["score"],
            reverse=True
        )

        if not outfit_list:

            st.warning("No outfit combinations are available.")

        else:

            st.success(
                f"Found {len(outfit_list)} possible combinations!"
            )

            for number, outfit in enumerate(outfit_list[:10], 1):

                top = outfit["top"]
                bottom = outfit["bottom"]

                # Find compatible optional jacket and shoes.
                jacket = best_matching_item(top, jackets)
                shoe = best_matching_item(bottom, shoes)

                st.subheader(f"🌟 Outfit {number}")

                st.caption(
                    f"Matching score: {outfit['score']}"
                )

                items = [top, bottom]

                if jacket:
                    items.append(jacket)

                if shoe:
                    items.append(shoe)

                cols = st.columns(len(items))

                for i, item in enumerate(items):

                    clothing_id, filename, category, colour, style, clothing_name = item

                    path = os.path.join(FOLDER, filename)

                    with cols[i]:

                        if os.path.exists(path):
                            st.image(
                                path,
                                use_container_width=True
                            )

                        st.write(clothing_name or category)
                        st.caption(f"Colour: {colour}")
                        st.caption(f"Style: {style}")

                st.divider()

            st.caption(
                "Note: These are basic recommendations based on "
                "the colour and style information saved for your clothes. "
                "They are not professional fashion judgements."
            )


# ---------------- AI SEARCH ----------------

elif page == "AI Search":

    st.header("🔍 Search Your Wardrobe")

    query = st.text_input(
        "What are you looking for?",
        placeholder="Example: blue shirt"
    )

    if st.button("Search"):

        if not query.strip():

            st.warning("Please enter something to search.")

        else:

            clothes = get_clothes()

            words = query.lower().split()

            results = []

            for item in clothes:

                description = (
                    str(item[2]) + " " +
                    str(item[3]) + " " +
                    str(item[4]) + " " +
                    str(item[5])
                ).lower()

                if all(word in description for word in words):
                    results.append(item)

            if results:

                st.success(f"Found {len(results)} matching items.")

                cols = st.columns(3)

                for i, item in enumerate(results):

                    clothing_id, filename, category, colour, style, clothing_name = item

                    path = os.path.join(FOLDER, filename)

                    with cols[i % 3]:

                        if os.path.exists(path):
                            st.image(
                                path,
                                use_container_width=True
                            )

                        st.subheader(clothing_name or category)
                        st.caption(f"Category: {category}")
                        st.caption(f"Colour: {colour}")
                        st.caption(f"Style: {style}")

            else:

                st.info("No matching clothes found.")
