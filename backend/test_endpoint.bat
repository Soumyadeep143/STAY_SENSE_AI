@echo off
setlocal enabledelayedexpansion
REM Comprehensive test script for Windows PowerShell/CMD
REM Run this from an elevated PowerShell in the backend directory

set PASSED=0
set FAILED=0
set TOTAL=0

echo ===================================================
echo Testing StaySense AI API Endpoints
echo ===================================================
echo Make sure your backend server is running on port 8000
echo.

call :RunTest "Test 1: Root (GET /)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/' -Method GET | ConvertTo-Json"
call :RunTest "Test 2: Health Check (GET /health)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -Method GET | ConvertTo-Json"
call :RunTest "Test 3: Agent Status (GET /api/v1/agents/status)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/agents/status' -Method GET | ConvertTo-Json"
call :RunTest "Test 4: Query Agents (POST /api/v1/agents/query)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/agents/query?query=Safe+hotel+in+Bangkok&persona=solo_female&use_behavior=true' -Method POST | ConvertTo-Json -Depth 10"
call :RunTest "Test 5: Planner Agent Analyze (POST /api/v1/agents/planner/analyze)" "$body = @{query='safe stay near MG Road'; persona='family'; budget='medium'; city='Bangalore'} | ConvertTo-Json -Compress; Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/agents/planner/analyze' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body | ConvertTo-Json -Depth 10"
call :RunTest "Test 6: Behavior Agent Analyze (POST /api/v1/agents/behavior/analyze)" "$body = @{location='Mumbai'; persona='solo_female'} | ConvertTo-Json -Compress; Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/agents/behavior/analyze' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body | ConvertTo-Json -Depth 10"
call :RunTest "Test 7: Advanced Recommendations (POST /api/v1/agents/recommendations/advanced)" "$body = @{query='luxury stay safe for solo female'; persona='solo_female'; budget='luxury'; priority_safety=$true; city='Mumbai'} | ConvertTo-Json -Compress; Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/agents/recommendations/advanced' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body | ConvertTo-Json -Depth 10"
call :RunTest "Test 8: Get System Stats (GET /api/v1/travel/stats)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/stats' -Method GET | ConvertTo-Json"
call :RunTest "Test 9: Advanced Search (POST /api/v1/travel/search/advanced)" "$body = @{country='Thailand'; city='Bangkok'; budget='medium'; traveler_type='solo_female'} | ConvertTo-Json -Compress; Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/search/advanced' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body | ConvertTo-Json -Depth 10"
call :RunTest "Test 10: Travel Analyze (POST /api/v1/travel/analyze)" "$body = @{query='safe stay for family near MG Road'; parameters=@{city='Bangalore'; travel_type='family'; safety_priority=8}} | ConvertTo-Json -Compress; Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/analyze' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body | ConvertTo-Json -Depth 10"
call :RunTest "Test 11: Get City Recommendations (GET /api/v1/travel/recommendations/{country}/{city})" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/recommendations/Thailand/Bangkok' -Method GET | ConvertTo-Json -Depth 10"
call :RunTest "Test 12: Get Area Details (GET /api/v1/travel/area/{country}/{city}/{area})" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/area/Thailand/Bangkok/Silom' -Method GET | ConvertTo-Json -Depth 10"
call :RunTest "Test 13: Get Countries (GET /api/v1/travel/locations/countries)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/locations/countries' -Method GET | ConvertTo-Json"
call :RunTest "Test 14: Get Cities (GET /api/v1/travel/locations/cities)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/locations/cities' -Method GET | ConvertTo-Json"
call :RunTest "Test 15: Get Areas (GET /api/v1/travel/locations/areas)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/locations/areas' -Method GET | ConvertTo-Json"
call :RunTest "Test 16: Compare Hotels (GET /api/v1/travel/hotels/comparison)" "Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/travel/hotels/comparison?hotel_ids=1,2,3' -Method GET | ConvertTo-Json -Depth 10"

echo ===================================================
echo TEST RESULTS SUMMARY
echo ===================================================
echo Total Tests: !TOTAL!
echo Passed:      !PASSED!
echo Failed:      !FAILED!
echo ===================================================

if !FAILED! GTR 0 (
    exit /b 1
)
exit /b 0

:RunTest
set "TEST_NAME=%~1"
set "PS_CMD=%~2"
set /a TOTAL+=1
echo [!TEST_NAME!]
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -Command "$ErrorActionPreference='Stop'; try { %PS_CMD% } catch { Write-Host 'Error:' $_.Exception.Message; exit 1 }"
if !ERRORLEVEL! EQU 0 (
    set /a PASSED+=1
    echo ✅ PASSED
) else (
    set /a FAILED+=1
    echo ❌ FAILED
)
echo.
exit /b 0
