# Supply Chain: Domain Guide (proposed revision, for review)

**Status of this document:** proposed replacement for the current domain guide, for product-owner review. It describes only what the application does today (28 December 2026). It is not a specification of what it should do. The current guide stays as it is until you accept or amend this one.

**How to read the labels**

- **Confirmed**: checked against the current application, its data and its automated tests. You can rely on it.
- **Inference**: a reasonable reading of names, data or structure. The application does not itself establish it. It needs your confirmation.
- **Open question**: a decision the product owner needs to make. The application gives no answer.

## Why this revision

The current guide was written when the application was an empty shell. Since then, three things have changed:

- **Data is loaded.** The application now holds a large set of real, anonymised online-marketplace data: orders, customers, sellers, products, payments and reviews. It also holds a separate set of store inventory figures.
- **Two business features exist.** The overview page shows how many orders were placed in a period, how that compares with the period before, and a day-by-day chart (OV-01). Below it, it shows how many of those orders are in each fulfilment stage (OV-02, section 5a). OV-02 is built and reviewed and waits for release.
- **An AI service connection is in place.** No feature uses it yet.

Several statements in the current guide are now wrong as a result. For example, it says there is no database, no sample data and no tests. Everything else, such as roles, requests and status workflows, is still absent, and this revision keeps those findings.

---

## 1. Summary for the reader

The application is a read-only view of historical online-marketplace data. Today you can do two things with it, on the overview page: see order volumes for a chosen period, and see how many of those orders are in each fulfilment stage. Nobody can enter, change, approve or delete anything. There are no users and no roles, and no workflow moves an order from one stage to another.

## 2. Purpose of the application

- **Confirmed:** The application is called "Supply Chain".
- **Confirmed:** Its one business feature answers the question "how many orders were placed, and is that more or fewer than before?" for any period the user chooses.
- **Confirmed:** The data comes from a public, anonymised record of a Brazilian online marketplace. Many small sellers sold to consumers there between September 2016 and October 2018. In this application every one of its dates is moved forward by 8 years, so the data runs from September 2024 to October 2026 (`app.db.date_shift`).
- **Confirmed:** A second, unrelated data set holds daily stock figures for 5 stores and 20 products, from 2024 to 2026 (2022 to 2024 in the source, moved forward by 2 years). Nothing in the application shows it yet.
- **Inference:** The application is meant to help operations staff watch the flow of orders and goods, from purchase through to delivery. This rests on its name, on the business areas it has reserved, and on the kind of data loaded. Only the order-volume part exists.
- **Open question:** Is the application a monitoring tool, which only looks at what happened, or will it also be used to run operations, such as placing or approving orders? Everything built so far only looks.
- **Open question:** Is this marketplace data the real subject of the product, or a stand-in until the business's own data is connected?

## 3. Roles and simulated identity

- **Confirmed:** There is no sign-in, no user account and no notion of who is using the application.
- **Confirmed:** There are no roles. Nothing separates, for example, an operations user from a manager or an administrator.
- **Confirmed:** There is no simulated identity: no test users, no switchable personas and no "act as" setting.
- **Confirmed:** Anyone who can reach the application sees exactly what everyone else sees. The order-volume feature was agreed to work this way until sign-in exists.
- **Inference:** The intended first user is an operations user who watches order activity. This is how the order-volume feature was described when it was agreed. The application itself does not know about any user type.
- **Open question:** Which roles should exist, and what should each be allowed to see and do?
- **Open question:** Should demonstrations use simulated users before real sign-in exists? If so, which personas?

## 4. Business entities

### 4.1 Marketplace data

All of this information is held for viewing only. Nothing in the application changes it.

- **Customer:** a person who placed an order, with their city, state and postcode area.
  - **Confirmed:** Each order has its own customer record. One real person who ordered several times has several records, linked by a shared identifier: there are 99,441 records for 96,096 distinct people.
  - **Inference:** "Customers" here are end consumers buying from the marketplace, not business clients of a supply chain.
- **Order:** one purchase by a customer.
  - **Confirmed:** An order records its status (section 7) and up to five dates: when it was placed, approved, handed to the carrier, delivered to the customer, and the delivery date the customer was promised.
  - **Confirmed:** 99,441 orders are loaded.
- **Order item:** one product line within an order.
  - **Confirmed:** Each item names the product, the seller who supplied it, its price, its delivery charge, and the date by which the seller had to send it.
  - **Confirmed:** An order can have several items, and 775 orders have none.
- **Seller:** a business that sold goods through the marketplace, with its city, state and postcode area.
  - **Confirmed:** 3,095 sellers are loaded.
- **Product:** an item that was sold.
  - **Confirmed:** Each product records its category and its physical size and weight. Its name is not recorded, only the length of its name and description.
  - **Confirmed:** Category names are in Portuguese, and an English translation is available for each.
- **Payment:** how an order was paid.
  - **Confirmed:** An order can have several payments. The methods recorded are credit card, boleto (a Brazilian bank payment slip), voucher and debit card, and a handful are "not defined".
- **Review:** a customer's score from 1 to 5 for an order, sometimes with a comment.
- **Location:** map coordinates for postcode areas, so that customers and sellers could be placed on a map.
  - **Confirmed:** Nothing in the application uses this yet.

### 4.2 Store inventory data

- **Confirmed:** For each store, product and day, this data records:
  - the stock level
  - units sold
  - units ordered
  - a demand forecast
  - the price and discount
  - the weather, whether there was a holiday or promotion, competitor pricing and the season
- **Confirmed:** It covers 5 stores in 4 regions and 20 products in 5 categories (clothing, electronics, furniture, groceries and toys), from 1 January 2024 to 1 January 2026 (1 January 2022 to 1 January 2024 in the source; every date is moved forward by 2 years, so there is no row for 29 February 2024).
- **Confirmed:** It does not connect to the marketplace data. Its products, dates and places are entirely separate.
- **Open question:** What is this data for? Is it a stand-in for the "inventory" business area, or for something else?

### 4.3 The application's business areas

- **Confirmed:** The application reserves five business areas: products, suppliers, inventory, orders and shipments.
- **Confirmed:** Only orders has a feature, the order-volume overview. The other four show nothing and accept nothing.
- **Confirmed:** A page layout awaiting review lists the menu items Dashboard, Orders, Products, Sellers and Inventory. Only Dashboard opens a page. The others are shown dimmed and cannot be selected.
- **Inference:** The marketplace "seller" is what the application calls a "supplier". The data has no separate supplier record.
- **Inference:** "Shipments" would be built from the carrier hand-over and delivery dates on each order. There is no separate shipment record: an order's delivery is recorded only as dates on the order.
- **Open question:** Are "sellers" and "suppliers" the same thing in this business? The menu under review says Sellers, while the reserved area is called suppliers.
- **Open question:** Do shipments need to be tracked separately from orders? For example, could one order arrive in several deliveries? The data cannot show this.

## 5. What users can see today: order volumes

The overview page shows one section with order volumes. All of the following is **Confirmed** and covered by automated tests.

1. **Opening the overview with no choices made** shows the most recent four weeks of data. That is 28 days, ending on the date of the latest order in the data, not today's date. With the current data this is 20 September to 17 October 2026.
2. **Orders placed** is the number of orders placed in the period, by the date each was placed.
   - Every order counts, whatever its status: a cancelled order still counts as placed.
   - An order counts once, however many items it contains.
3. **Change from previous period** compares the total with the same number of days just before the period. For example, a 28-day period is compared with the 28 days before it.
   - It is shown as a whole percentage with its sign: "+14%", "0%" or "−98%". Exact halves round away from zero.
   - If the earlier period had no orders, it reads "No earlier orders to compare" and shows no percentage.
4. **The daily chart** has one bar for every day of the period, including days with no orders. The daily figures always add up to the total.
5. **Selecting a day** shows its date and exact count, for example "24 November 2025: 1,176 orders". A day can be selected with the mouse or the keyboard.
6. **Choosing a period:** the user picks a start date and an end date. The figures, the comparison and the chart all follow the new period.
   - Any period of one day or more is accepted, including dates before or after the data. Those show zero.
   - There is no maximum length.
7. **Busy and waiting states:** while new figures load, the previous ones stay on screen, dimmed. If the user changes the period again before an answer arrives, only the latest answer is used.

- **Confirmed:** The default period opens on a sharp fall (8 orders against 527 before it, shown as "−98%"). This is because the data stops in October 2026, not because of a real collapse in orders. This was accepted when the feature was agreed.
- **Open question:** Should the overview say how current the data is, so users are not misled by the drop at the end? This was set aside for a later feature.
- **Open question:** Should orders be filterable by product category, seller, location or status? This was set aside for a later feature.

## 5a. What users can see today: fulfilment status

Below the order volumes, the overview shows a "Fulfilment status" section (OV-02). All of the following is **Confirmed** and covered by automated tests. It is built and reviewed, and waits for release.

1. **It covers the same orders as the order volumes:** the orders placed in the period the order-volume section shows. The five stage counts always add up to "Orders placed".
2. **Five stages, always all shown, in this order:** Awaiting approval, With seller, With carrier, Delivered, Cancelled. A stage with no orders shows 0.
3. **How an order gets its stage** (decided by the product owner, 2026-12-28):
   - An order with status "canceled" or "unavailable" is **Cancelled**, whatever dates it has.
   - Otherwise its furthest recorded date decides: a delivery date → **Delivered**; else a carrier hand-over date → **With carrier**; else an approval date → **With seller**; else **Awaiting approval**. The status is not used, and dates out of sequence do not matter.
   - The stage is the one at the end of the data, not at the end of the chosen period.
4. **A note under the counts** says: "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status."
5. **The counts are plain text.** Nothing can be clicked; opening the orders behind a count comes later (OV-12).
6. **Data not available:** the section shows only "Fulfilment status is not available right now." If only the order volumes fail, this section keeps its last counts (decided 2026-12-28).

With the current data, the default period shows Cancelled 8 and every other stage 0, for the same reason the order volumes fall sharply at the end of the data.

## 6. Requests and who can see them

- **Confirmed:** The application has no concept of a "request". Nothing can be submitted, reviewed or tracked.
- **Confirmed:** Because there are no requests and no users, there are no visibility rules. Every visitor sees the same order figures for the whole marketplace.
- **Confirmed:** The order-volume and fulfilment-status features show only counts. It never shows individual orders, customers, sellers or amounts paid.
- **Open question:** What is a "request" in this business: a purchase request, a stock transfer, something else, or the same thing as an order?
- **Open question:** Once users exist, should some people see only part of the data, such as one region or their own sellers?

## 7. Status values and what currently happens at each one

An order's status is recorded in the data. **No workflow moves an order from one status to another.** The data is a historical snapshot and the application cannot change it. The order volumes count every order as placed, whatever its status. The fulfilment-status section uses the status in one case only: "canceled" and "unavailable" orders are Cancelled; for every other order the dates decide its stage (section 5a).

| Status | Orders | What currently happens | Likely meaning |
|---|---|---|---|
| delivered | 96,478 | Counted as placed. Nothing else. | **Inference:** the customer received the goods. |
| shipped | 1,107 | Counted as placed. Nothing else. | **Inference:** handed to the carrier, not yet delivered. |
| canceled | 625 | Counted as placed. Nothing else. | **Inference:** cancelled before completion. |
| unavailable | 609 | Counted as placed. Nothing else. | **Inference:** could not be fulfilled, perhaps because the goods were unavailable. |
| invoiced | 314 | Counted as placed. Nothing else. | **Inference:** invoiced, not yet shipped. |
| processing | 301 | Counted as placed. Nothing else. | **Inference:** being prepared. |
| created | 5 | Counted as placed. Nothing else. | **Inference:** placed, not yet approved. |
| approved | 2 | Counted as placed. Nothing else. | **Inference:** payment approved, not yet prepared. |

- **Confirmed:** The order counts in this table were read from the data on 28 December 2026.
- **Confirmed:** Statuses and dates do not always agree. 8 orders marked delivered have no delivery date, and 14 orders marked delivered have no approval date.
- **Inference:** The likely order of stages is created, approved, processing, invoiced, shipped, delivered, with canceled and unavailable as ways an order can end early. Nothing in the application defines this order. It is read from the names and dates only.
- **Open question:** Which statuses should the business use, in what order, and who (if anyone) may move an order between them?
- **Confirmed (decided 2026-12-28, OV-02):** Cancelled and unavailable orders keep counting as "placed", and appear in the fulfilment stages as Cancelled, so the stage counts add up to the same total.
- **Confirmed (decided 2026-12-28, OV-02):** When an order's status and dates disagree, the dates decide its fulfilment stage, except for cancelled and unavailable orders (section 5a).

## 8. Access and error cases

All of the following are **Confirmed**.

- **Who someone is:** no action is ever refused because of who someone is. There are no users and no restricted actions.
- **Start after end:** if the chosen start date is after the end date, the user sees "The start date must be on or before the end date." The figures for the last valid period stay on screen.
- **Data not available:** if the order data cannot be read, the section shows only "Order volumes are not available right now." It shows no figures, rather than a misleading zero. This happens when the data has not been loaded, or when the orders are missing from it.
- **Connection lost:** if the application cannot be reached at all, users see the same "not available" message.
- **Nothing can be broken:** the application reads the data in a way that cannot change it, so no visitor can alter or delete anything.
- **Reloading the data:** a technical person can reload the data from its source files. A reload replaces all of it at once. If a source file is not in the expected shape, the reload stops and the previous data stays in use. A missing source file is skipped, and the rest still loads.
- **AI service:** if the AI service has not been set up, any feature that needs it reports that it is unavailable. No feature needs it yet.

- **Open question:** Once roles exist, what should users be told when they try something they are not allowed to do?
- **Open question:** Who should be allowed to reload the data, and how often should it be refreshed? Today it is a manual technical step, and the data is a fixed historical snapshot.

## 9. Workflows not yet implemented

**Confirmed:** None of the following exist today. They are listed so you can decide which ones matter. Their presence here does not mean they are planned.

- Signing in, and recognising users and their roles.
- Adding, editing or removing any order, customer, seller, product, payment, review or stock record.
- Raising, reviewing, approving or rejecting any kind of request.
- Moving an order between statuses, or any status workflow at all.
- Tracking shipments or deliveries as their own records.
- Viewing products, sellers, customers, payments, reviews or store inventory.
- Filtering order volumes by category, seller, location or status.
- Showing how current the data is.
- Restricting what different users can see.
- Any feature that uses the AI service.
- Regular or automatic data refreshes.

## 10. Decisions needed from the product owner

These collect the open questions above into one list, in a suggested order:

1. Is the product a monitoring tool or an operations tool, and is the marketplace data its real subject or a stand-in (section 2)?
2. Are sellers the same as suppliers, and what is the store inventory data for (section 4)?
3. Which order statuses the business uses, in what order, and whether cancelled and unavailable orders count as "placed" (section 7).
4. Which roles exist, and what each can see and do (sections 3 and 6).
5. What a "request" is, if anything (section 6).
6. Whether the overview should show how current the data is, and which order filters matter most (section 5).
7. Who may reload the data, and how often (section 8).
