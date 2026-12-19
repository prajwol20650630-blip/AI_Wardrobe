
import streamlit as st
import os
import uuid
from PIL import Image

from recognition import recognize_clothing

from database import (
    create_table,
    register_user,
    authenticate_user,
    add_clothing,
    get_clothes,
    delete_clothing,
    update_clothing
)

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="AI Wardrobe",
    page_icon="👗",
    layout="wide"
)

# ---------------- DATABASE ----------------

create_table()

FOLDER = "clothes"
os.makedirs(FOLDER, exist_ok=True)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #f5eaff, #e9f3ff, #fff0f5
    );
}

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #d9c7ff, #c9e5ff
    );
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

# ---------------- CATEGORIES ----------------

CATEGORIES = [
    "T-shirt", "Shirt", "Sweater", "Hoodie",
    "Jacket", "Denim Jacket", "Jeans",
    "Trousers", "Shorts", "Skirt",
    "Shoes", "Sneakers", "Boots",
    "Dress", "Other"
]

# ---------------- SESSION ----------------

if "user" not in st.session_state:
    st.session_state.user = None


# ---------------- IMAGE HELPER ----------------

def image_path(filename, user_id):
    # New images are stored in separate user folders.
    personal_path = os.path.join(
        FOLDER, str(user_id), filename
    )

    # Old images are kept in the original clothes folder.
    old_path = os.path.join(FOLDER, filename)

    if os.path.exists(personal_path):
        return personal_path

    if os.path.exists(old_path):
        return old_path

    return None


# ---------------- COLOUR MATCHING ----------------

def colour_score(colour1, colour2):

    c1 = str(colour1).lower()
    c2 = str(colour2).lower()

    neutral = [
        "black", "white", "grey", "gray",
        "beige", "cream", "brown", "navy"
    ]

    if c1 == c2:
        return 3

    if any(c in c1 for c in neutral):
        return 2

    if any(c in c2 for c in neutral):
        return 2

    matches = {
        "blue": ["white", "beige", "grey", "gray", "black", "cream"],
        "red": ["black", "white", "blue", "grey", "gray"],
        "green": ["beige", "white", "black", "brown"],
        "yellow": ["blue", "white", "black", "grey", "gray"],
        "pink": ["white", "grey", "gray", "blue", "black"],
        "purple": ["white", "black", "grey", "gray", "beige"],
        "orange": ["blue", "white", "black"],
        "brown": ["cream", "white", "beige", "blue"]
    }

    for colour, values in matches.items():

        if colour in c1 and any(x in c2 for x in values):
            return 3

        if colour in c2 and any(x in c1 for x in values):
            return 3

    return 0


# ---------------- STYLE MATCHING ----------------

def style_score(style1, style2):

    s1 = str(style1).lower()
    s2 = str(style2).lower()

    if s1 == s2:
        return 3

    groups = [
        ["casual", "streetwear", "sporty"],
        ["formal", "office", "business"],
        ["elegant", "party", "festive"],
        ["traditional", "ethnic"]
    ]

    for group in groups:

        if any(x in s1 for x in group):
            if any(x in s2 for x in group):
                return 2

    return 1


def outfit_score(top, bottom):

    return (
        colour_score(top[3], bottom[3])
        + style_score(top[4], bottom[4])
    )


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

    best = ranked[0]

    score = (
        colour_score(base_item[3], best[3])
        + style_score(base_item[4], best[4])
    )

    return best if score >= 2 else None


# ==================================================
# LOGIN AND REGISTRATION
# ==================================================

if st.session_state.user is None:

    st.markdown(
        "<h1 style='text-align:center;'>👗 AI Wardrobe</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center;'>"
        "Your Personal AI Fashion Stylist"
        "</p>",
        unsafe_allow_html=True
    )

    st.write("")

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "✨ Create Account"]
        )

        with login_tab:

            st.subheader("Welcome Back!")

            with st.form("login_form"):

                email = st.text_input("Email address")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                login_button = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if login_button:

                    if not email or not password:
                        st.warning("Enter your email and password.")

                    else:

                        user = authenticate_user(email, password)

                        if user:

                            st.session_state.user = user

                            st.success("Login successful!")

                            st.rerun()

                        else:
                            st.error("Incorrect email or password.")

        with register_tab:

            st.subheader("Create Your Account")

            with st.form("register_form"):

                username = st.text_input("Your name")

                email = st.text_input("Email address")

                password = st.text_input(
                    "Create password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm password",
                    type="password"
                )

                register_button = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

                if register_button:

                    if not username.strip() or not email.strip():
                        st.warning("Please enter your name and email.")

                    elif "@" not in email or "." not in email:
                        st.warning("Please enter a valid email.")

                    elif len(password) < 8:
                        st.warning(
                            "Password must contain at least 8 characters."
                        )

                    elif password != confirm_password:
                        st.error("Passwords do not match.")

                    else:

                        success, message, user_id = register_user(
                            username,
                            email,
                            password
                        )

                        if success:

                            st.success(message)

                            st.session_state.user = {
                                "id": user_id,
                                "username": username.strip()
                            }

                            os.makedirs(
                                os.path.join(FOLDER, str(user_id)),
                                exist_ok=True
                            )

                            st.rerun()

                        else:
                            st.error(message)

    st.stop()


# ==================================================
# LOGGED-IN USER
# ==================================================

user = st.session_state.user

user_id = user["id"]

username = user["username"]

USER_FOLDER = os.path.join(FOLDER, str(user_id))

os.makedirs(USER_FOLDER, exist_ok=True)

# ---------------- SIDEBAR ----------------

st.sidebar.title("👗 AI Wardrobe")

st.sidebar.success(f"Welcome, {username}!")

st.sidebar.caption("Your personal wardrobe")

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

if st.sidebar.button("🚪 Logout", use_container_width=True):

    st.session_state.user = None

    st.rerun()


# ---------------- MAIN TITLE ----------------

st.title("👕 AI Wardrobe")

st.write("### Your Personal AI Clothing Assistant")

st.caption(f"Logged in as {username}")


# ==================================================
# HOME
# ==================================================

if page == "Home":

    st.header(f"Welcome, {username}! ✨")

    clothes = get_clothes(user_id)

    col1, col2 = st.columns(2)

    col1.metric(
        "My Clothing Items",
        len(clothes)
    )

    col2.metric(
        "Clothing Categories",
        len(set(item[2] for item in clothes))
    )

    st.subheader("Your Personal Fashion Assistant")

    st.info("📸 Upload and recognize your clothes.")

    st.info("👔 Organize your personal wardrobe.")

    st.info("✏️ Correct clothing names and categories.")

    st.info("✨ Discover matching outfit combinations.")

    st.info("🔍 Search your clothing collection.")

    st.success(
        "Your wardrobe is private to your account."
    )


# ==================================================
# ADD CLOTHES
# ==================================================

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

                    category = str(
                        result.get("Category", "Other")
                    )

                    colour = str(
                        result.get("Colour", "Unknown")
                    )

                    style = str(
                        result.get("Style", "Unknown")
                    )

                    filename = str(uuid.uuid4()) + ".jpg"

                    path = os.path.join(
                        USER_FOLDER,
                        filename
                    )

                    image.save(path, format="JPEG")

                    add_clothing(
                        user_id,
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

                    st.error(
                        f"Could not process this image: {error}"
                    )


# ==================================================
# MY WARDROBE
# ==================================================

elif page == "My Wardrobe":

    st.header("👔 My Clothing Collection")

    clothes = get_clothes(user_id)

    if not clothes:

        st.info("Your wardrobe is empty. Add clothes first.")

    else:

        st.write(f"Total items: {len(clothes)}")

        cols = st.columns(3)

        for i, item in enumerate(clothes):

            clothing_id, filename, category, colour, style, clothing_name = item

            path = image_path(filename, user_id)

            with cols[i % 3]:

                if path:
                    st.image(path, use_container_width=True)

                st.subheader(clothing_name or category)

                st.write("Category:", category)

                st.write("Colour:", colour)

                st.write("Style:", style)

                with st.expander("✏️ Edit Clothing"):

                    new_name = st.text_input(
                        "Clothing name",
                        value=clothing_name or category,
                        key=f"name_{user_id}_{clothing_id}"
                    )

                    current_category = (
                        category if category in CATEGORIES else "Other"
                    )

                    new_category = st.selectbox(
                        "Correct category",
                        CATEGORIES,
                        index=CATEGORIES.index(current_category),
                        key=f"category_{user_id}_{clothing_id}"
                    )

                    if st.button(
                        "Save Changes",
                        key=f"save_{user_id}_{clothing_id}"
                    ):

                        if new_name.strip():

                            success = update_clothing(
                                user_id,
                                clothing_id,
                                new_name.strip(),
                                new_category
                            )

                            if success:
                                st.success("Clothing updated!")
                                st.rerun()
                            else:
                                st.error("Could not update clothing.")

                        else:

                            st.warning("Enter a clothing name.")

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{user_id}_{clothing_id}"
                ):

                    deleted = delete_clothing(
                        user_id,
                        clothing_id
                    )

                    if deleted:

                        # Only delete files in this user's folder.
                        personal_path = os.path.join(
                            USER_FOLDER,
                            filename
                        )

                        if os.path.exists(personal_path):
                            os.remove(personal_path)

                        st.success("Clothing deleted!")

                        st.rerun()

                    else:
                        st.error("Could not delete clothing.")


# ==================================================
# AI OUTFIT SUGGESTIONS
# ==================================================

elif page == "AI Outfit Suggestions":

    st.header("✨ AI Outfit Stylist")

    st.write(
        "Discover outfit combinations using your own clothes."
    )

    clothes = get_clothes(user_id)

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
            "Add at least one top and one bottom "
            "to receive outfit suggestions."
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

                if occasion != "Any Style":

                    selected_style = occasion.lower()

                    combined_style = (
                        str(top[4]).lower()
                        + " "
                        + str(bottom[4]).lower()
                    )

                    if selected_style in combined_style:
                        score += 3

                outfit_list.append({
                    "top": top,
                    "bottom": bottom,
                    "score": score
                })

        outfit_list.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        st.success(
            f"Found {len(outfit_list)} possible combinations!"
        )

        for number, outfit in enumerate(outfit_list[:10], 1):

            top = outfit["top"]

            bottom = outfit["bottom"]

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

                path = image_path(filename, user_id)

                with cols[i]:

                    if path:
                        st.image(
                            path,
                            use_container_width=True
                        )

                    st.write(clothing_name or category)

                    st.caption(f"Colour: {colour}")

                    st.caption(f"Style: {style}")

            st.divider()

        st.caption(
            "Recommendations use colour and style rules. "
            "They are suggestions, not guaranteed fashion matches."
        )


# ==================================================
# AI SEARCH
# ==================================================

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

            clothes = get_clothes(user_id)

            words = query.lower().split()

            results = []

            for item in clothes:

                description = (
                    str(item[2]) + " "
                    + str(item[3]) + " "
                    + str(item[4]) + " "
                    + str(item[5])
                ).lower()

                if all(word in description for word in words):
                    results.append(item)

            if results:

                st.success(
                    f"Found {len(results)} matching items."
                )

                cols = st.columns(3)

                for i, item in enumerate(results):

                    clothing_id, filename, category, colour, style, clothing_name = item

                    path = image_path(filename, user_id)

                    with cols[i % 3]:

                        if path:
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
