
import streamlit as st
import os
import uuid
from PIL import Image

from recognition import recognize_clothing
from database import (
    create_table,
    add_clothing,
    get_clothes,
    delete_clothing
)

# Application settings
st.set_page_config(
    page_title="AI Wardrobe",
    page_icon="👕",
    layout="wide"
)

FOLDER = "clothes"
os.makedirs(FOLDER, exist_ok=True)

create_table()

st.title("👕 AI Wardrobe")
st.write("Your personal AI clothing assistant.")

# Navigation
page = st.sidebar.radio(
    "Navigation",
    [
        "Add Clothes",
        "My Wardrobe",
        "AI Outfit Suggestions",
        "AI Search"
    ]
)

# Add clothes
if page == "Add Clothes":

    st.header("📸 Upload Your Clothes")

    files = st.file_uploader(
        "Choose clothing pictures",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True
    )

    if st.button("Recognize and Save"):

        if not files:
            st.warning("Upload some pictures first.")

        else:

            for file in files:

                image = Image.open(file).convert("RGB")

                with st.spinner("AI is recognizing your clothes..."):
                    result = recognize_clothing(image)

                filename = str(uuid.uuid4()) + ".jpg"
                path = os.path.join(FOLDER, filename)

                image.save(path, format="JPEG")

                add_clothing(
                    filename,
                    result["Category"],
                    result["Colour"],
                    result["Style"]
                )

                st.image(image, width=200)

                st.write("Category:", result["Category"])
                st.write("Colour:", result["Colour"])
                st.write("Style:", result["Style"])

                st.success("Saved successfully!")

# Display wardrobe
elif page == "My Wardrobe":

    st.header("👔 My Clothing Collection")

    clothes = get_clothes()

    if not clothes:
        st.info("Your wardrobe is empty.")

    else:

        cols = st.columns(3)

        for i, item in enumerate(clothes):

            clothing_id, filename, category, colour, style = item
            path = os.path.join(FOLDER, filename)

            with cols[i % 3]:

                if os.path.exists(path):
                    st.image(path, use_container_width=True)

                st.write("Category:", category)
                st.write("Colour:", colour)
                st.write("Style:", style)

                if st.button(
                    "Delete",
                    key=f"delete_{clothing_id}"
                ):

                    if os.path.exists(path):
                        os.remove(path)

                    delete_clothing(clothing_id)
                    st.rerun()

# Outfit suggestions
elif page == "AI Outfit Suggestions":

    st.header("✨ Outfit Suggestions")

    clothes = get_clothes()

    shirts = [
        c for c in clothes
        if c[2] in ["T-shirt", "Shirt", "Sweater", "Hoodie"]
    ]

    bottoms = [
        c for c in clothes
        if c[2] in ["Jeans", "Trousers", "Shorts", "Skirt"]
    ]

    shoes = [
        c for c in clothes
        if c[2] in ["Shoes", "Sneakers", "Boots"]
    ]

    if not shirts or not bottoms:
        st.warning(
            "Add at least one top and one bottom "
            "to generate outfits."
        )

    else:

        st.write("Here are combinations from your wardrobe:")

        count = 0

        for shirt in shirts:

            for bottom in bottoms:

                if count >= 10:
                    break

                count += 1

                st.subheader(f"Outfit {count}")

                cols = st.columns(3)

                items = [shirt, bottom]

                if shoes:
                    matching_shoe = shoes[
                        (count - 1) % len(shoes)
                    ]
                    items.append(matching_shoe)

                for i, item in enumerate(items):

                    path = os.path.join(FOLDER, item[1])

                    with cols[i]:
                        if os.path.exists(path):
                            st.image(
                                path,
                                use_container_width=True
                            )

                        st.caption(
                            item[3] + " " + item[2]
                        )

                st.divider()

        st.caption(
            "These are basic combinations. "
            "We'll add smarter colour and style matching next."
        )

# AI Search
elif page == "AI Search":

    st.header("🔍 Search Your Wardrobe")

    query = st.text_input(
        "What are you looking for?",
        placeholder="Example: My blue shirt"
    )

    if st.button("Search"):

        clothes = get_clothes()

        words = query.lower().split()

        results = []

        for item in clothes:

            description = (
                item[2] + " " + item[3] + " " + item[4]
            ).lower()

            if any(word in description for word in words):
                results.append(item)

        if results:

            cols = st.columns(3)

            for i, item in enumerate(results):

                path = os.path.join(FOLDER, item[1])

                with cols[i % 3]:

                    if os.path.exists(path):
                        st.image(path, use_container_width=True)

                    st.caption(
                        item[3] + " " + item[2]
                    )

        else:
            st.info("No matching clothes found.")
