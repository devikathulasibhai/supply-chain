# Supply Chain: Domain Guide (draft for review)

**Status of this document:** draft, for product-owner review. It describes only what the application does today. It is not a specification of what it should do.

**How to read the labels**

- **Confirmed**: checked against the current application. You can rely on it.
- **Inference**: a reasonable reading of names or structure. The application does not actually do it. It needs your confirmation.
- **Open question**: a decision the product owner needs to make. The application gives no answer.

---

## 1. Summary for the reader

The application is an empty shell at this stage. It has a name, a blank home page, a way to check that the service is running, and folders laid out for five business areas. None of those areas does anything yet. Users cannot view, enter, change or approve any business information.

Most of this guide therefore records what is **absent**. Those absences are deliberate findings. They don't mean information was left out.

## 2. Purpose of the application

- **Confirmed:** The application is called "Supply Chain". Its home page shows that title and nothing else.
- **Confirmed:** The application can report that it is running. This is a technical check, not a business feature.
- **Inference:** The application is meant to support supply chain management. This rests only on its name and on the names of the five business areas in section 4.
- **Open question:** What business problem should the application solve, and for whom? Possible answers include tracking stock, placing orders with suppliers, and following deliveries. The application does not yet show which.

## 3. Roles and simulated identity

- **Confirmed:** There is no sign-in, no user account and no notion of who is using the application.
- **Confirmed:** There are no roles. Nothing separates, for example, a requester from an approver or an administrator.
- **Confirmed:** There is no simulated identity either: no test users, no switchable personas and no "act as" setting.
- **Confirmed:** Anyone who can reach the application sees exactly what everyone else sees.
- **Open question:** Which roles should exist? What should each be allowed to see and do?
- **Open question:** Should early versions use simulated users for demonstration before real sign-in exists? If so, which personas?

## 4. Business entities

The application has five reserved business areas: **products, suppliers, inventory, orders and shipments.** Each one has a place set aside on both the screen side and the service side. All of those places are empty.

- **Confirmed:** None of these five areas stores, shows or accepts any information. None of them has defined fields, such as a product name, a supplier contact or a quantity.
- **Confirmed:** The application stores no information at all. There is no database and no saved data of any kind.
- **Confirmed:** There is no sample or starter data.
- **Inference:** The intended meanings are probably the everyday ones:
  - *Product:* an item the business buys, holds or sells.
  - *Supplier:* a company the business buys from.
  - *Inventory:* how much of each product is on hand, and possibly where.
  - *Order:* a request to buy or move products.
  - *Shipment:* the physical movement of goods for an order.

  These meanings are not defined anywhere in the application.
- **Open question:** Which of these entities are in scope for the first release? What information must each one hold?
- **Open question:** How do the entities relate to each other? For example, does an order belong to one supplier? Can a shipment cover part of an order?

## 5. Requests and who can see them

- **Confirmed:** The application has no concept of a "request". Nothing can be submitted, reviewed or tracked.
- **Confirmed:** Because there are no requests and no users, there are no visibility rules. No rule makes something "visible only to its creator" or "visible to approvers".
- **Open question:** What is a "request" in this business? Is it a purchase request, a stock transfer, something else, or the same thing as an order?
- **Open question:** Who should be able to see a request: only the person who raised it, their team, approvers, or everyone?

## 6. Status values and what happens at each one

- **Confirmed:** No status values exist anywhere in the application. Nothing is "draft", "submitted", "approved", "shipped" or similar.
- **Confirmed:** Because there are no statuses, nothing happens when an item reaches one. There are no notifications, stock changes or hand-offs.
- **Open question:** Which statuses should each entity move through? Orders and shipments are the likely candidates.
- **Open question:** For each status, who can move an item into it? What should happen as a result? Can an item move backwards, for example from "approved" back to "draft"?

## 7. Access and error cases

- **Confirmed:** No action is refused because of who someone is. There are no users and no restricted actions.
- **Confirmed:** If someone asks the service for anything other than the "is it running" check, it answers that the thing was not found. This is the only error a user can currently meet.
- **Confirmed:** No business-level checks exist. For example, nothing stops an order of zero items or a duplicate supplier, because nothing can be entered yet.
- **Open question:** What should users be told when they try something they're not allowed to do? For example, should they be told an item exists but is restricted, or simply that it doesn't exist?
- **Open question:** Which business mistakes must the application prevent? Examples include ordering more stock than a supplier can provide, or shipping an order that has not been approved.

## 8. Workflows not yet implemented

**Confirmed:** None of the following exist today. They are listed so you can decide which ones matter. Their presence here does not mean they are planned.

- Signing in, and recognising users and their roles.
- Adding, viewing, editing or removing products, suppliers, inventory, orders or shipments.
- Raising, reviewing, approving or rejecting any kind of request.
- Moving any item between statuses.
- Restricting what different users can see or do.
- Loading sample data for demonstrations.
- Any automated checks confirming the business behaviour above. There are no tests yet, so nothing about business behaviour is verified automatically.

## 9. Decisions needed from the product owner

These collect the open questions above into one list, in a suggested order:

1. What problem the application solves, and for whom (section 2).
2. Which of the five business areas are in the first release (section 4).
3. What a "request" is, and how it relates to orders (section 5).
4. Which roles exist and what each can see and do (sections 3 and 5).
5. The status lifecycle for each entity that has one (section 6).
6. Which business mistakes the application must prevent, and how refusals are explained to users (section 7).
7. Whether to use simulated users and sample data for early demos (sections 3 and 4).
