# Functions
Balling ideas for functions.

## ORG
```
add_org(organization_name)
add_org_contact(organization_id, PERSON person)

get_org(organization_id)
get_org(organization_name) -> organization_id

get_org_contacts(organization_id)

remove_organization(organization_id)
```

## PERSON
```
add_person(full_name, phone_number, email_adress)

get_person(full_name) -> person_id
get_person(phone_number) -> person_id
get_person(email_adress) -> person_id

remove_person(person_id)
```

## ORDER
Order status can be one of:
* PLACED
* PRINTED (worker is handling it)
* WAITING (not in the queue for printing)
* CANCELLED
* DISPATCHED

### ORDER
```
add_order(link_id, status=placed, order_placed_time=time.now(), DELIVERY_ADRESS shipping_target)

get_order(link_id) -> order_id
get_order(DELIVERY_ADRESS) -> order_id
get_order(worker_id) -> order_id

# Wait order in case of stock shortage, for example
add_wait_order(link_id, status=waiting, order_placed_time=time.now())

assign_worker(order_id, assignment_time=time.now(), worker_id, status=PRINTED)
dispatch_order(order_id, order_handled_time=time.now())

# Orders cannot be deleted from the database
cancel_order(order_id, ordered_handled_time=time.now())
```

### ORDER_ITEM
```
add_order_item(order_id, product_id, num_items)

change_order_item(order_item, product_id, num_items)

get_order_item(order_id) -> order_item
get_order_item(product_id) -> order_item
```

### SHIPPING_TARGET
```
# Use person is a parameter that copies the Person details 
# if link_id == person_id. Default is False.
add_delivery_adress(order_id, link_id, use_person=true, house_adress, post_number, city)
add_delivery_adress(order_id, link_id, full_name, email_adress, phone_number, house_adress, post_number, city)

change_delivery(order_id, param_to_change, change)
```

## WORKER
```
# Alias needs to be checked for existance inside the function
# Creates a new PERSON row
add_worker(full_name, phone_number, e_mail, alias, contract_start=time.now(), total_orders=0) 

get_worker(full_name) -> worker_id
get_worker(alias) -> worker_id

# Creates new PERSON row
add_emergency_contact(worker_id, full_name, phone_number, e_mail, relationship)
remove_emergency_contact(emergency_id)

# NOTE: delete worker is not supported. If a worker quits, orders are still tied to them 
# so it makes more trouble

clock_in(worker_id, DATETIME=time.now())
clock_out(worker_id, DATETIME=time.now())

# In case a worker slips and adds a wrong time, ex.
clear_day(worker_id)
```

## PRODUCT
Location is a string that helps workers narrow down 
where the product is located. 
Imagine a location "A5-14 DF". 'A' would be the "corridor" 
'5' would be section of the corridor. In the section, '14' would 
be the shelf and 'DF' is a clear label on the product box to 
find the right box among many others.

Status for the delivery can be one of:
* PENDING
* DEBITED (order accepted and paid for)
* DELIVERED (order in the warehouse)
* HANDLED (order is on the shelves)
```
add_product(product_name, location, stock)

get_product(product_name) -> product_id
get_product(location) -> product_id

update_stock(product_id, new_stock)
update_location(product_id, new_location)

delete_product(product_id)

create_product_delivery(product_id, order_placed=time.now(), status=PENDING)

# Updates status to DEBITED
debit_delivery(delivery_id)

# Expected delivery time is separarate because the delivery time may 
# not be known during the order.
update_expected_time(delivery_id, expected_delivery_time)

# Updates status to DELIVERED
delivery_in_house(delivery_id)

# A worker has gone through the box 
# and updated the stock. Status 
# updated to HANDLED.
delivery_handled(delivery_id)
```
