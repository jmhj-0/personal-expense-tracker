import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import logging
import os
from typing import Optional, Dict, Any

# Constants
CATEGORIES = ["Food", "Transport", "Entertainment", "Utilities", "Other"]
CURRENCIES = ["USD", "EUR", "GBP"]
FREQUENCIES = ["Weekly", "Monthly", "Yearly"]
DB_PATH = os.getenv('EXPENSE_DB_PATH', 'expenses.db')

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def init_db() -> None:
    """
    Initialize the database and create tables if they don't exist.
    Adds necessary columns to existing tables.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS expenses (
                            id INTEGER PRIMARY KEY,
                            date TEXT,
                            category TEXT,
                            amount REAL,
                            description TEXT,
                            tags TEXT,
                            currency TEXT,
                            is_recurring INTEGER DEFAULT 0,
                            frequency TEXT
                        )''')
            # Add columns if not exists
            try:
                c.execute("ALTER TABLE expenses ADD COLUMN tags TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass  # Column already exists
            try:
                c.execute("ALTER TABLE expenses ADD COLUMN currency TEXT DEFAULT 'USD'")
            except sqlite3.OperationalError:
                pass
            try:
                c.execute("ALTER TABLE expenses ADD COLUMN is_recurring INTEGER DEFAULT 0")
            except sqlite3.OperationalError:
                pass
            try:
                c.execute("ALTER TABLE expenses ADD COLUMN frequency TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            c.execute('''CREATE TABLE IF NOT EXISTS budgets (
                            category TEXT PRIMARY KEY,
                            amount REAL
                        )''')
            conn.commit()
        logging.info("Database initialized successfully.")
    except sqlite3.Error as e:
        logging.error(f"Database initialization error: {e}")
        st.error("Failed to initialize database.")

def add_expense(date: str, category: str, amount: float, description: str, tags: str, currency: str, is_recurring: int = 0, frequency: str = '') -> None:
    """
    Add a new expense to the database.

    Args:
        date: Date of the expense (YYYY-MM-DD).
        category: Category of the expense.
        amount: Amount spent.
        description: Description of the expense.
        tags: Tags for the expense.
        currency: Currency of the amount.
        is_recurring: 1 if recurring, 0 otherwise.
        frequency: Frequency if recurring.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO expenses (date, category, amount, description, tags, currency, is_recurring, frequency) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                      (date, category, amount, description, tags, currency, is_recurring, frequency))
            conn.commit()
        logging.info(f"Expense added: {description}")
    except sqlite3.Error as e:
        logging.error(f"Error adding expense: {e}")
        st.error("Failed to add expense.")

def get_expenses(filters: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """
    Retrieve expenses from the database with optional filters.

    Args:
        filters: Dictionary of filter criteria.

    Returns:
        DataFrame of expenses.
    """
    query = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if filters:
        if filters.get('start_date'):
            query += " AND date >= ?"
            params.append(filters['start_date'])
        if filters.get('end_date'):
            query += " AND date <= ?"
            params.append(filters['end_date'])
        if filters.get('category') and filters['category'] != 'All':
            query += " AND category = ?"
            params.append(filters['category'])
        if filters.get('min_amount') is not None:
            query += " AND amount >= ?"
            params.append(filters['min_amount'])
        if filters.get('max_amount') is not None:
            query += " AND amount <= ?"
            params.append(filters['max_amount'])
        if filters.get('search'):
            query += " AND description LIKE ?"
            params.append(f"%{filters['search']}%")
    try:
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query(query, conn, params=params)
        return df
    except sqlite3.Error as e:
        logging.error(f"Error retrieving expenses: {e}")
        st.error("Failed to retrieve expenses.")
        return pd.DataFrame()

def update_expense(id: int, date: str, category: str, amount: float, description: str, tags: str, currency: str, is_recurring: int = 0, frequency: str = '') -> None:
    """
    Update an existing expense.

    Args:
        id: Expense ID.
        date, category, amount, description, tags, currency, is_recurring, frequency: Updated values.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("UPDATE expenses SET date=?, category=?, amount=?, description=?, tags=?, currency=?, is_recurring=?, frequency=? WHERE id=?",
                      (date, category, amount, description, tags, currency, is_recurring, frequency, id))
            conn.commit()
        logging.info(f"Expense updated: ID {id}")
    except sqlite3.Error as e:
        logging.error(f"Error updating expense: {e}")
        st.error("Failed to update expense.")

def delete_expense(id: int) -> None:
    """
    Delete an expense by ID.

    Args:
        id: Expense ID to delete.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("DELETE FROM expenses WHERE id=?", (id,))
            conn.commit()
        logging.info(f"Expense deleted: ID {id}")
    except sqlite3.Error as e:
        logging.error(f"Error deleting expense: {e}")
        st.error("Failed to delete expense.")

def set_budget(category: str, amount: float) -> None:
    """
    Set or update budget for a category.

    Args:
        category: Category name.
        amount: Budget amount.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("INSERT OR REPLACE INTO budgets (category, amount) VALUES (?, ?)", (category, amount))
            conn.commit()
        logging.info(f"Budget set for {category}: {amount}")
    except sqlite3.Error as e:
        logging.error(f"Error setting budget: {e}")
        st.error("Failed to set budget.")

def get_budgets() -> pd.DataFrame:
    """
    Retrieve all budgets.

    Returns:
        DataFrame of budgets.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query("SELECT * FROM budgets", conn)
        return df
    except sqlite3.Error as e:
        logging.error(f"Error retrieving budgets: {e}")
        st.error("Failed to retrieve budgets.")
        return pd.DataFrame()

# Main app
def main():
    st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")
    st.title("Personal Expense Tracker")

    # Add CSS for borders
    st.markdown("""
    <style>
    .stPlotlyChart {
        border: 1px solid #ddd;
        padding: 10px;
        border-radius: 5px;
    }
    </style>
    """, unsafe_allow_html=True)

    init_db()

    # Filters
    with st.sidebar.expander("Filters"):
        start_date = st.date_input("Start Date")
        end_date = st.date_input("End Date")
        category_filter = st.selectbox("Category", ["All"] + CATEGORIES)
        min_amount = st.number_input("Min Amount", min_value=0.0, step=0.01)
        max_amount = st.number_input("Max Amount", min_value=0.0, step=0.01, value=10000.0)
        search = st.text_input("Search Description")

    filters = {
        'start_date': str(start_date) if start_date else None,
        'end_date': str(end_date) if end_date else None,
        'category': category_filter,
        'min_amount': min_amount,
        'max_amount': max_amount,
        'search': search
    }

    # Budgets
    with st.sidebar.expander("Budgets"):
        budget_threshold = st.slider("Budget Warning Threshold (%)", 50, 100, 80) / 100
        st.session_state['budget_threshold'] = budget_threshold
        budget_category = st.selectbox("Category for Budget", CATEGORIES)
        budget_amount = st.number_input("Budget Amount", min_value=0.0, step=0.01)
        if st.button("Set Budget"):
            set_budget(budget_category, budget_amount)
            st.success("Budget set!")

        # Display current budgets
        df_budgets = get_budgets()
        if not df_budgets.empty:
            st.write("Current Budgets:")
            st.dataframe(df_budgets)

    # Sidebar for input
    with st.sidebar.expander("Add New Expense"):
        date = st.date_input("Date")
        category = st.selectbox("Category", CATEGORIES)
        amount = st.number_input("Amount", min_value=0.0, step=0.01)
        description = st.text_input("Description")
        tags = st.text_input("Tags")
        currency = st.selectbox("Currency", CURRENCIES)
        is_recurring = st.checkbox("Recurring Expense")
        frequency = st.selectbox("Frequency", FREQUENCIES) if is_recurring else ""

        if st.button("Add Expense"):
            if amount > 0 and description.strip():
                add_expense(str(date), category, amount, description.strip(), tags.strip(), currency, 1 if is_recurring else 0, frequency)
                st.success("Expense added!")
            else:
                st.error("Amount must be greater than 0 and description cannot be empty")

    # Main content
    st.header("Expenses Overview")
    df = get_expenses(filters)
    if not df.empty:
        st.dataframe(df)

        # Budget Overview
        df_budgets = get_budgets()
        if not df_budgets.empty:
            st.subheader("Budget Overview")
            for _, budget in df_budgets.iterrows():
                cat = budget['category']
                budg = budget['amount']
                spent = df[df['category'] == cat]['amount'].sum() if not df.empty else 0.0
                if spent > budg:
                    st.error(f"Over budget for {cat}: Spent ${spent:.2f}, Budget ${budg:.2f}")
                elif spent > budg * st.session_state.get('budget_threshold', 0.8):
                    st.warning(f"Close to budget for {cat}: Spent ${spent:.2f}, Budget ${budg:.2f}")
                else:
                    st.info(f"{cat}: Spent ${spent:.2f} of ${budg:.2f}")

        # Visualizations
        st.header("Visualizations")

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(df, x='category', y='amount', title="Expenses by Category")
            st.plotly_chart(fig)

            # Pie chart
            fig_pie = px.pie(df, values='amount', names='category', title="Expense Distribution")
            st.plotly_chart(fig_pie)

        with col2:
            fig2 = px.line(df, x='date', y='amount', title="Expenses Over Time")
            st.plotly_chart(fig2)

            # Cumulative spending
            df_cum = df.sort_values('date').copy()
            df_cum['cumulative'] = df_cum['amount'].cumsum()
            fig_cum = px.line(df_cum, x='date', y='cumulative', title="Cumulative Spending")
            st.plotly_chart(fig_cum)

        # Budget vs Spent
        df_budgets = get_budgets()
        if not df_budgets.empty:
            budget_data = []
            for _, budget in df_budgets.iterrows():
                cat = budget['category']
                budg = budget['amount']
                spent = df[df['category'] == cat]['amount'].sum() if not df.empty else 0
                budget_data.append({'Category': cat, 'Amount': budg, 'Type': 'Budget'})
                budget_data.append({'Category': cat, 'Amount': spent, 'Type': 'Spent'})
            df_budget_chart = pd.DataFrame(budget_data)
            fig_budget = px.bar(df_budget_chart, x='Category', y='Amount', color='Type', barmode='group', title="Budget vs Spent by Category")
            st.plotly_chart(fig_budget)
    else:
        st.write("No expenses recorded yet.")

    with st.sidebar.expander("Edit/Delete Expense"):
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Update Expense"):
                st.session_state['show_update'] = True
                st.session_state['show_delete'] = False
        with col2:
            if st.button("Delete Expense"):
                st.session_state['show_delete'] = True
                st.session_state['show_update'] = False

        if st.session_state.get('show_update', False):
            st.subheader("Update Expense")
            update_id = st.number_input("Enter Expense ID to Update", min_value=1, step=1, key="update_id")
            if update_id and update_id in df['id'].values:
                expense = df[df['id'] == update_id].iloc[0]
                with st.form("update_form"):
                    st.write("Update Details:")
                    edit_date = st.date_input("Date", value=pd.to_datetime(expense['date']))
                    edit_category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(expense['category']))
                    edit_amount = st.number_input("Amount", value=float(expense['amount']), min_value=0.0, step=0.01)
                    edit_description = st.text_input("Description", value=expense['description'])
                    edit_tags = st.text_input("Tags", value=expense['tags'])
                    edit_currency = st.selectbox("Currency", CURRENCIES, index=CURRENCIES.index(expense['currency']))
                    edit_is_recurring = st.checkbox("Recurring Expense", value=bool(expense['is_recurring']))
                    edit_frequency = st.selectbox("Frequency", FREQUENCIES, index=FREQUENCIES.index(expense['frequency']) if expense['frequency'] in FREQUENCIES else 0) if edit_is_recurring else ""
                    if st.form_submit_button("Update"):
                        update_expense(update_id, str(edit_date), edit_category, edit_amount, edit_description, edit_tags, edit_currency, 1 if edit_is_recurring else 0, edit_frequency)
                        st.success("Expense updated successfully!")
                        st.session_state['show_update'] = False
                        st.rerun()
            elif update_id:
                st.error("Expense ID not found.")

        if st.session_state.get('show_delete', False):
            st.subheader("Delete Expense")
            delete_option = st.selectbox("Delete Option", ["By ID", "By Category", "By Date", "All Data"])
            if delete_option == "By ID":
                delete_id = st.number_input("Enter Expense ID to Delete", min_value=1, step=1, key="delete_id")
                if delete_id and delete_id in df['id'].values:
                    expense = df[df['id'] == delete_id].iloc[0]
                    st.write("Expense Details:")
                    st.json(expense.to_dict())
                    if st.button("Confirm Delete"):
                        delete_expense(delete_id)
                        st.success("Expense deleted successfully!")
                        st.session_state['show_delete'] = False
                        st.rerun()
                elif delete_id:
                    st.error("Expense ID not found.")
            elif delete_option == "By Category":
                del_cat = st.selectbox("Select Category to Delete", CATEGORIES)
                if st.button("Confirm Delete Category"):
                    # Delete all in category
                    ids_to_delete = df[df['category'] == del_cat]['id'].tolist()
                    for id in ids_to_delete:
                        delete_expense(id)
                    st.success(f"Deleted all expenses in {del_cat}")
                    st.session_state['show_delete'] = False
                    st.rerun()
            elif delete_option == "By Date":
                del_date = st.date_input("Select Date to Delete")
                if st.button("Confirm Delete Date"):
                    ids_to_delete = df[df['date'] == str(del_date)]['id'].tolist()
                    for id in ids_to_delete:
                        delete_expense(id)
                    st.success(f"Deleted all expenses on {del_date}")
                    st.session_state['show_delete'] = False
                    st.rerun()
            elif delete_option == "All Data":
                if st.button("Confirm Delete All"):
                    # Delete all
                    ids_to_delete = df['id'].tolist()
                    for id in ids_to_delete:
                        delete_expense(id)
                    st.success("All expenses deleted!")
                    st.session_state['show_delete'] = False
                    st.rerun()

    with st.sidebar.expander("Export/Import Data"):
        if st.button("Export Filtered Expenses to CSV"):
            df_export = get_expenses(filters)
            csv = df_export.to_csv(index=False)
            st.download_button("Download CSV", csv, "expenses.csv", "text/csv")

        uploaded_file = st.file_uploader("Upload CSV to Import Expenses", type="csv")
        if uploaded_file is not None:
            df_import = pd.read_csv(uploaded_file)
            # Assume CSV has columns: date,category,amount,description,tags,currency,is_recurring,frequency
            for _, row in df_import.iterrows():
                tags = row.get('tags', '') if 'tags' in row else ''
                currency = row.get('currency', 'USD') if 'currency' in row else 'USD'
                is_recurring = row.get('is_recurring', 0) if 'is_recurring' in row else 0
                frequency = row.get('frequency', '') if 'frequency' in row else ''
                add_expense(str(row['date']), row['category'], row['amount'], row['description'], tags, currency, is_recurring, frequency)
            st.success("Expenses imported successfully!")

    with st.sidebar.expander("Reports"):
        if st.button("Generate Summary Report"):
            total_spent = df['amount'].sum()
            category_totals = df.groupby('category')['amount'].sum()
            report = f"Total Spent: ${total_spent:.2f}\n\nCategory Breakdown:\n"
            for cat, amt in category_totals.items():
                report += f"{cat}: ${amt:.2f}\n"
            st.text_area("Summary Report", report, height=200)

if __name__ == "__main__":
    main()