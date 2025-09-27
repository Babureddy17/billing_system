_# Streamlit Billing System

A simple and intuitive billing system built with Streamlit and Python. This application helps manage customers, products, and invoices with ease. It features a clean user interface and a lightweight SQLite database for data storage.

## Features

* **Dashboard:** Get a quick overview of your business with key metrics like total customers, products, invoices, and revenue.
* **Customer Management:** Add, view, and delete customer information.
* **Product Management:** Add, view, and delete products and their prices.
* **Invoice Creation:** Generate new invoices for customers, add multiple items, and apply taxes and discounts.
* **Invoice History:** View a detailed history of all past invoices and generate PDF versions for printing or sending to clients.

## Getting Started

### Prerequisites

* Python 3.7+
* pip

### Installation

1. **Clone the repository:**

2. **Create a virtual environment (recommended):**

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
   ```
3. **Install the dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

1. **Run the Streamlit app:**

   ```bash
   streamlit run app.py
   ```
2. Open your web browser and go to `http://localhost:8501`.

## File Structure

```
billing_system/
├── app.py            # Main Streamlit application
├── database.py       # Database management (SQLite)
├── requirements.txt  # Python dependencies
└── README.md         # Project documentation
```

_
