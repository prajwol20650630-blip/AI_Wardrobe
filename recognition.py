
import streamlit as st
from sentence_transformers import SentenceTransformer, util

@st.cache_resource
def load_ai():
    model = SentenceTransformer("clip-ViT-B-32")

    labels = {
        "Category": [
            "T-shirt", "Shirt", "Jeans", "Trousers",
            "Shorts", "Jacket", "Hoodie", "Sweater",
            "Dress", "Skirt", "Shoes", "Sneakers",
            "Boots", "Coat", "Cap"
        ],

        "Colour": [
            "Black", "White", "Blue", "Red",
            "Green", "Yellow", "Pink", "Purple",
            "Brown", "Grey", "Beige", "Orange"
        ],

        "Style": [
            "Casual", "Formal", "Sporty",
            "Traditional", "Streetwear"
        ]
    }

    prompts = []

    for group, values in labels.items():
        for value in values:
            prompts.append((group, value))

    descriptions = [
        f"a photograph of {value} clothing"
        for group, value in prompts
    ]

    embeddings = model.encode(
        descriptions,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    return model, prompts, embeddings


def recognize_clothing(image):

    model, prompts, embeddings = load_ai()

    image_embedding = model.encode(
        image,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    scores = util.cos_sim(
        image_embedding,
        embeddings
    )[0]

    results = {}

    for group in ["Category", "Colour", "Style"]:

        indexes = [
            i for i, item in enumerate(prompts)
            if item[0] == group
        ]

        best = max(
            indexes,
            key=lambda i: scores[i].item()
        )

        results[group] = prompts[best][1]

        results[group + "_score"] = round(
            scores[best].item() * 100, 1
        )

    return results
