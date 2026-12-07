# Warehouse Database Project
This is a project for DEV26M_DTB. I am planning on simulating a warehouse 
with a MySQL database. The warehouse is inspired by a warehouse I work out 
that specializes in small electronics (capacitors, resistors, microcontrollers, ...).

The warehouse is part of an online store. To remove some complications I removed 
the shipping part. It does not introduce any new concepts and just makes the 
project larger than it needs to be.

I will expand the description after making the ER diagram as describing parts I 
potentially will not add just adds extra work.

```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ITEM : contains
  ORDER ||--|| ORDER_STATUS : has 
  ITEM ||--|| LOC : has
  ITEM ||--|{ NUM_IN_STOCK : has
  ITEM o{--o{ DELIVERY : has
  DELIVERY ||--|| DELIVERY_DATE : has
  DELIVERY ||--|| DELIVERY_STATUS : has
  WORKER ||--o{ ORDER : handles
```

Diagram above gives a very high level look on the desired flow of the warehouse. 
Customer can place one or more orders which are then handled by exactly one worker. 
The worker can have as many orders as they want. Even zero is allowed in case the worker 
is doing something else. Every order has a status that can be one of: Unhandled, 
Pending, Done or On Hold. An order contains one or more items. Every item has a single location 
in the warehouse. An item has a stock that is more than zero, otherwise the customer 
is not able to order the item. In case a delivery is present for an item, the customer 
is able to place an order, but that order will be put on hold until the Delivery status is 
"Handled". Other statuses for the delivery can be Placed, In Transit, Delivered and Handled.
