# PriceCompare

A Flask prototype that shows Amazon and Walmart (US) search results side by side, with a product spec written for it.

**[Read the product requirements document (PDF)](docs/PriceCompare_Product_Requirements_Document_PRD.pdf)**

![PriceCompare results page](docs/screenshot.png)

## What testing showed
- Listings at $3.00 and $8.31 ranked as cheapest, probably instalment prices. Walmart titles starting with those carrier names are now hidden.
- A phone with a defective sensor ranked first. Listings labelled defective are now hidden.
- Other iPhone models still appear in an iPhone 15 search. This is logged as AC13 and not yet built.

## Status
A local prototype, tested only by me. It has not been released or tested with shoppers. I built it with AI help.

## Run it (Windows)
1. `python -m venv env`
2. `env\Scripts\activate`
3. `pip install -r requirements.txt`
4. Copy `env.example` to `.env` and add your RapidAPI key. Subscribe to Real-Time Amazon Data and Real-Time Walmart Data.
5. `python app.py`, then open http://127.0.0.1:5000