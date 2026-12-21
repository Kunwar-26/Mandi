# 🥭 MANDI — Your AI Purchasing Assistant for Food Businesses

Running a café, bakery, cloud kitchen, or restaurant is hard enough without having to double-check every supplier bill by hand.

**MANDI** is a simple, smart purchasing assistant built for Indian food businesses. Just snap or upload a photo of your supplier's bill—in under 2 minutes, MANDI checks the math, compares prices against local wholesale rates, and writes a polite WhatsApp message you can send to your supplier with one tap to ask for a better rate.

---

## Why Kitchen Owners Use MANDI

- **Catch Overcharging Instantly:** Suppliers often raise prices quietly by ₹10–₹50 per unit. MANDI spots price increases right away and shows you how much you can save.
- **No More Confusing Pack Sizes:** Whether a bill says `500g x 20`, `15L tin`, `bori (50kg)`, or `peti (20kg)`, MANDI automatically converts everything into simple `per kg` or `per litre` prices so you can compare suppliers fairly.
- **Spot Billing & GST Mistakes:** Automatically checks quantity × rate + GST on every line item so you never overpay due to a calculation error.
- **Polite 1-Tap WhatsApp Negotiation:** Don't know how to word a rate-revision message? MANDI drafts a respectful message (in **Professional English**, **Warm**, or **Hinglish**) that you can review and send straight on WhatsApp.

---

## How It Works (in 3 Simple Steps)

1. **Upload Your Bill (or Try a Sample):** Snap a photo or upload a PDF of any recent supplier bill. Want to see how it works first? Click one of the sample bills (**Bengaluru Café** or **Mumbai Bakery**) to test it immediately.
2. **Review Your Instant Audit:** See your total bill, any math errors, and every item where you're paying more than the local market benchmark—along with your estimated monthly savings in `₹`.
3. **Send Your Counter-Offer on WhatsApp:** Pick your preferred message tone, make any edits you like, and click **Open WhatsApp** to send it to your supplier.

---

## How to Install & Use MANDI on Your Computer

Before you begin, make sure **Python** and **Node.js** are installed on your computer.

### Step 1: Download the App
Download or clone the preview version (`Mandi-preview-1`) onto your computer and open the folder.

### Step 2: Start the Bill-Checking Engine
Open a terminal inside the `api` folder and run:
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000
```
*(Optional: If you want to scan your own real bill photos/PDFs, add your `GEMINI_API_KEY` in a `.env` file. Without a key, you can still explore the full app using the built-in sample bills.)*

### Step 3: Start the MANDI Screen
Open a second terminal inside the `web` folder and run:
```powershell
npm install
npm run dev
```
Now open your browser and go to **`http://localhost:3000`**—you're ready to audit your first bill!

---

## What's Coming Next

- **Group Buying (Save Together):** Pool orders for oil, dairy, flour, and packaging with nearby cafés and bakeries to unlock bulk wholesale discounts.
- **Automatic Recipe Costing:** Know right away when a change in butter, milk, or coffee bean prices affects your profit on each menu item.
- **Shelf-Life & Waste Alerts:** Get gentle reminders before ingredients expire so less food goes to waste.
