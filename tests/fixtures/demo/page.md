+++
summary = "A tiny shop used to test the generator."
description = "Demo case."
architecture_alt = "No diagram."

[[stats]]
label = "Order lines"
value = "{{ rows('fct_order_line') | int }}"
+++

## Findings {#findings}

Jakarta sold {{ value('01', table=1, where={'kota': 'Jakarta'}, col='omzet') | idr }}, {{ ratio(value('01', table=1, where={'kota': 'Jakarta'}, col='omzet'), value('01', table=1, where={'kota': 'Bandung'}, col='omzet'), 1) }} times Bandung.

{{ star_schema() }}

{{ data_table('01', 1) }}

### Revenue {#finding-01}

{{ finding('01') }}
