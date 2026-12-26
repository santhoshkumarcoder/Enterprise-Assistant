Business glossary (spec 7.2). Apply these definitions exactly; state which ones you used.

- revenue: SUM(sales.order_items.quantity * sales.order_items.unit_price) for order items
  belonging to orders where sales.orders.status = 'completed'. Cancelled and pending orders
  contribute zero revenue.
- active customer: a customer with at least one 'completed' order in the trailing 90 days from
  the current date.
- last quarter: the most recently completed calendar quarter (Jan-Mar, Apr-Jun, Jul-Sep,
  Oct-Dec) before the current date, not the last 90 days.
- fiscal year: this dataset has no separate fiscal calendar; fiscal year means the calendar
  year (Jan 1 to Dec 31).
- currency: every unit_price is in US dollars (USD). There is no currency-conversion table, so
  do not assume any other currency.
- time zone: all dates and timestamps are stored and compared in UTC.
