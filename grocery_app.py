import streamlit as st
import json
import os
from datetime import datetime
import recipe_recs as recipe_recs
import sys

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

INVENTORY_FILE = resource_path("data/inventory.json")
HISTORY_FILE = resource_path("data/inventory_history.json")
RECIPE_FILE = recipe_recs.recipes_list
# ---------- Utility Functions ----------
def load_data(file):
    if os.path.exists(file):
        with open(file, "r") as f:
            return json.load(f)
    return {}

def save_data(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)

def update_history(inventory):
    history = load_data(HISTORY_FILE)
    if not isinstance(history, list):
        history = []

    snapshot = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "inventory": {
            f"{cat}_{item}": data["quantity"]
            for cat, items in inventory.items()
            for item, data in items.items()
        }
    }
    history.append(snapshot)
    save_data(HISTORY_FILE, history)


# ---------- Load Inventory ----------
inventory = load_data(INVENTORY_FILE)

# ---------- UI ----------
st.set_page_config(page_title="Grocery Inventory Manager", layout="wide")
st.title("🛒 Grocery Inventory Manager")

action = st.radio("Choose an action:", [
    "📦 Update Inventory",
    "➕ Add Category",
    "➕ Add Item",
    "🗑️ Delete Item",
    "🗑️ Delete Category",
    "📝 View Grocery List",
    "🍽️ Recommend Recipes",
    "📈 View Historical Trends"
])

# ---------- Update Inventory ----------
if action == "📦 Update Inventory":
    st.subheader("Update Inventory")
    for category, items in inventory.items():
        st.markdown(f"### 🗂️ {category}")
        for item, data in items.items():
            new_qty = st.number_input(
                f"{item} (Threshold: {data['threshold']})",
                value=data['quantity'], min_value=0, key=f"{category}_{item}_qty"
            )
            new_thresh = st.number_input(
                f"{item} Threshold",
                value=data['threshold'], min_value=0, key=f"{category}_{item}_thresh"
            )
            inventory[category][item]['quantity'] = new_qty
            inventory[category][item]['threshold'] = new_thresh

    if st.button("Save Inventory"):
        save_data(INVENTORY_FILE, inventory)

        # Initialize history if empty
        if not os.path.exists(HISTORY_FILE) or not load_data(HISTORY_FILE):
            snapshot = {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "inventory": {
                    f"{cat}_{item}": data["quantity"]
                    for cat, items in inventory.items()
                    for item, data in items.items()
                }
            }
            save_data(HISTORY_FILE, [snapshot])
        else:
            update_history(inventory)

        st.success("Inventory updated!")
        st.rerun()


# ---------- Add Category ----------
elif action == "➕ Add Category":
    st.subheader("Add New Category")
    st.text_input("Enter new category name", key="new_category")
    if st.button("Add Category"):
        new_category = st.session_state.new_category
        if new_category and new_category not in inventory:
            inventory[new_category] = {}
            save_data(INVENTORY_FILE, inventory)
            st.success(f"Category '{new_category}' added!")
            st.session_state.new_category = ""
            st.rerun()

# ---------- Add Item ----------
elif action == "➕ Add Item":
    st.subheader("Add New Item to Category")
    selected_category = st.selectbox("Select category", list(inventory.keys()))
    st.text_input("Item name", key="new_item")
    st.number_input("Quantity", min_value=0, key="new_qty")
    st.number_input("Threshold", min_value=0, key="new_threshold")

    if st.button("Add Item"):
        item = st.session_state.new_item
        qty = st.session_state.new_qty
        threshold = st.session_state.new_threshold

        if selected_category and item:
            inventory[selected_category][item] = {
                "quantity": qty,
                "threshold": threshold
            }
            save_data(INVENTORY_FILE, inventory)
            st.success(f"Item '{item}' added to '{selected_category}'!")
            st.session_state.new_item = ""
            st.session_state.new_qty = 0
            st.session_state.new_threshold = 0
            st.rerun()

# ---------- Delete Item ----------
elif action == "🗑️ Delete Item":
    st.subheader("Delete Item from Category")
    del_category = st.selectbox("Select category", list(inventory.keys()), key="del_category")
    if del_category:
        del_item = st.selectbox("Select item to delete", list(inventory[del_category].keys()), key="del_item")
        if st.button("Delete Item"):
            del inventory[del_category][del_item]
            save_data(INVENTORY_FILE, inventory)
            st.success(f"Deleted item '{del_item}' from '{del_category}'")
            st.rerun()

# ---------- Delete Category ----------
elif action == "🗑️ Delete Category":
    st.subheader("Delete Entire Category")
    del_whole_category = st.selectbox("Select category to delete", list(inventory.keys()), key="del_whole_category")
    if st.button("Delete Category"):
        del inventory[del_whole_category]
        save_data(INVENTORY_FILE, inventory)
        st.success(f"Deleted category '{del_whole_category}'")
        st.rerun()

# ---------- View Grocery List ----------
elif action == "📝 View Grocery List":
    st.subheader("Grocery List")
    grocery_list = {}
    for category, items in inventory.items():
        needed = [item for item, data in items.items() if data['quantity'] < data['threshold']]
        if needed:
            grocery_list[category] = needed

    if grocery_list:
        for category, items in grocery_list.items():
            st.markdown(f"**{category}**: " + ", ".join(items))
    else:
        st.success("You're all stocked up!")
# ---------- Recommend Recipes----------
elif action == "🍽️ Recommend Recipes":
    st.subheader("Recommended Recipes Based on Your Inventory")

    # Flatten inventory into a set of available ingredients
    available_ingredients = {
        item for category in inventory.values()
        for item, data in category.items()
        if data["quantity"] > 0
    }

    # Match recipes
    matched_recipes = []
    for recipe in RECIPE_FILE:
        used = [i for i in recipe["ingredients_used"] if i in available_ingredients]
        missing = [i for i in recipe["ingredients_used"] if i not in available_ingredients]
        if len(missing) <= 2:
            matched_recipes.append({
                "name": recipe["name"],
                "ingredients_used": used,
                "missing_ingredients": missing,
                "cuisine": recipe["cuisine"],
                "difficulty": recipe["difficulty"]
            })

    # ✅ Limit to top 2 recommendations
    matched_recipes = matched_recipes[:2]

    # Wrap matched recipes in the desired JSON structure
    output_json = {
        "recommended_recipes": matched_recipes
    }

    # Wrap matched recipes in the desired JSON structure
    output_json = {
        "recommended_recipes": matched_recipes
    }

    # Display results
    if matched_recipes:
        for r in output_json["recommended_recipes"]:
            st.markdown(f"### 🍽️ {r['name']}")
            st.markdown(f"- **Cuisine**: {r['cuisine']}")
            st.markdown(f"- **Difficulty**: {r['difficulty']}")
            st.markdown(f"- ✅ Ingredients You Have: {', '.join(r['ingredients_used'])}")
            if r["missing_ingredients"]:
                st.markdown(f"- ❌ Missing: {', '.join(r['missing_ingredients'])}")
            st.markdown("---")
    else:
        st.info("No matching recipes found. Try updating your inventory.")



# ---------- View Historical Trends ----------
elif action == "📈 View Historical Trends":
    st.subheader("Historical Trends")
    history = load_data(HISTORY_FILE)
    if history:
        item_keys = history[-1]["inventory"].keys()
        for item_key in item_keys:
            data = {
                entry["date"]: entry["inventory"].get(item_key, 0)
                for entry in history
            }
            st.line_chart(data)
