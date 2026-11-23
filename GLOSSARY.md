# Brigade

Demand-driven staff scheduling for restaurants: each restaurant's demand decides how many staff it needs per slot, and the schedule places its staff members to cover that.

## Tenancy and people

**Restaurant**:
The tenant. Every staff member, shift, availability entry, visitor event and schedule belongs to exactly one restaurant.
_Avoid_: Tenant (in product language), venue, location

**User**:
Someone who can sign in. Has exactly one role and belongs to exactly one restaurant.
_Avoid_: Account

**Role**:
What a user may do: `manager` or `worker`.
_Avoid_: Using "role" for kitchen/floor (that is a station)

**Manager**:
A user who runs the restaurant's schedule. Not scheduled themselves.
_Avoid_: Owner, admin, boss

**Staff member**:
A person the schedule can place in slots, with a station and a weekly limit. May exist before they have a user.
_Avoid_: Employee, worker (as a noun for the person), team member

**Station**:
The part of the restaurant a staff member works in: `kitchen` or `floor`. Each staff member has exactly one.
_Avoid_: Role, position, department

**Weekly limit**:
The most shifts a staff member can work in a week. There is no minimum.
_Avoid_: Max shifts, contract hours

## Time

**Shift**:
A named time block the restaurant runs, e.g. lunch 11–16, dinner 17–23.
_Avoid_: Turn, service

**Slot**:
One shift on one day of the week, e.g. Monday lunch.
_Avoid_: Shift (for a specific day), time slot

**Week**:
Monday to Sunday. Schedules are made one week at a time.

**Weekend slot**:
Any slot from Friday dinner to Sunday dinner. Weekend slots are shared out evenly across staff members.
_Avoid_: Weekend (for just Saturday and Sunday)

## Availability

**Availability**:
A staff member's standing answer for each slot: preferred, available or unavailable. Applies every week until they change it.
_Avoid_: Preferences (for the whole thing), constraints

## Demand

**Visitor event**:
One signal from the restaurant's website: a visit, a menu view or a reservation click.
_Avoid_: Hit, analytics event

**Demand**:
The weighted sum of visitor events per weekday and hour of a typical week: the last 4 weeks of visitor events, divided by 4 and rounded to a whole number.
_Avoid_: Traffic, load, busyness

**Station capacity**:
How much demand one staff member at a station can handle. Set per restaurant.
_Avoid_: Ratio, throughput

**Staffing need**:
How many staff members each station needs in a slot: demand divided by station capacity, at least one and capped. A schedule never assigns more than the need.
_Avoid_: Headcount, requirement

## Schedule

**Schedule**:
The set of assignments for one restaurant and one week. There is one at a time; generating again replaces it.
_Avoid_: Rota, roster, plan

**Assignment**:
One staff member placed in one slot at their station.
_Avoid_: Rota entry, booking

**Shortfall**:
Staffing need the schedule could not cover.
_Avoid_: Gap, understaffing

**Satisfaction**:
The share of a staff member's preferred slots the schedule granted, out of what they could have been granted (their preferred slots, capped by their weekly limit). A staff member with no preferred slots has no satisfaction.
_Avoid_: Happiness, wellbeing score

**Team satisfaction**:
The average satisfaction of the staff members who have one.
_Avoid_: Team score
