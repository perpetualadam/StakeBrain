# Enhancement #2 - Competition Codes Research

## Football-Data.org API Competition Codes

Based on the official Football-Data.org API documentation, here are the competition codes for the 5 new competitions to be added:

### Target Competitions for Enhancement #2

| Competition | Code | ID | Full Name | Country/Region |
|-------------|------|----|-----------| ---------------|
| **FA Cup** | `FAC` | `2055` | FA Cup | England |
| **EFL Cup** | `FLC` | `2139` | Football League Cup | England |
| **Copa del Rey** | `CDR` | `2079` | Copa del Rey | Spain |
| **UEFA Europa League** | `EL` | `2146` | UEFA Europa League | Europe |
| **UEFA Europa Conference League** | `UCL` | `2154` | UEFA Conference League | Europe |

### Current Competitions (for reference)

| Competition | Code | ID | Full Name |
|-------------|------|----|-----------| 
| Premier League | `PL` | `2021` | Premier League |
| Bundesliga | `BL1` | `2002` | Bundesliga |
| La Liga | `PD` | `2014` | Primera Division |
| Serie A | `SA` | `2019` | Serie A |
| Ligue 1 | `FL1` | `2015` | Ligue 1 |
| Champions League | `CL` | `2001` | UEFA Champions League |

### API Endpoint Format

The Football-Data.org API uses this format for competition data:
```
GET https://api.football-data.org/v4/competitions/{id}/matches
```

### Implementation Notes

1. **Free Tier Limitations**: Need to verify these competitions are available in the free tier
2. **Rate Limiting**: Maintain 10 requests/minute limit (6+ second delays)
3. **Data Quality**: These are official competitions with reliable fixture and result data
4. **Seasonal Data**: All competitions should have current season fixtures and historical results

### Next Steps

1. Test API access for each competition code
2. Verify data availability and quality
3. Update `setup_soccer_data.py` with new competition codes
4. Add corresponding league entries to database
5. Test fixture collection and score updates

### API Testing Commands

```bash
# Test each competition (replace {API_KEY} with actual key)
curl -H "X-Auth-Token: {API_KEY}" https://api.football-data.org/v4/competitions/2055/matches
curl -H "X-Auth-Token: {API_KEY}" https://api.football-data.org/v4/competitions/2139/matches  
curl -H "X-Auth-Token: {API_KEY}" https://api.football-data.org/v4/competitions/2079/matches
curl -H "X-Auth-Token: {API_KEY}" https://api.football-data.org/v4/competitions/2146/matches
curl -H "X-Auth-Token: {API_KEY}" https://api.football-data.org/v4/competitions/2154/matches
```
