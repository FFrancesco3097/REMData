# Mureș Real Estate Intelligence

## Project Goal

Build a real estate market intelligence platform for Târgu Mureș that helps agencies, investors, and developers make data-driven decisions.

## Version 0.1

### Features

* Scrapes apartment listings from OLX
* Extracts:

  * Price
  * Surface
  * Number of rooms
  * Neighborhood (when identifiable)
* Calculates:

  * Average property price
  * Average surface area
  * Average €/m²
* Generates reports by:

  * Number of rooms
  * Neighborhood
* Exports CSV reports and charts

## Initial Findings

### Highest Identified €/m²

| Neighborhood | Avg €/m² |
| ------------ | -------- |
| Cornișa      | 2218     |
| 7 Noiembrie  | 2178     |
| Unirii       | 2066     |
| Tudor        | 2051     |

### Best Value Areas

| Neighborhood | Avg €/m² |
| ------------ | -------- |
| Mureșeni     | 1508     |
| Dâmbu        | 1748     |

## Next Steps

### Version 0.2

* Improve neighborhood detection
* Parse individual listing pages
* Extract:

  * Floor
  * Description
  * Building year
  * Agency/private seller
* Reduce "Unknown" listings

### Version 0.3

* Fair Price Score
* Undervalued property detection
* Neighborhood ranking

### Version 1.0

* Market dashboard
* Historical tracking
* Predictive pricing models
* Investment opportunity scoring
