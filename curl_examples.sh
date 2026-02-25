#!/usr/bin/env bash
# =============================================================================
# curl_examples.sh — Manual race condition testing for Repair Service API
# =============================================================================
# Prerequisites: curl, jq
# Run: bash curl_examples.sh
# =============================================================================

BASE_URL="http://localhost:8000"

echo "=== Step 1: Get tokens ==="

DISPATCHER_TOKEN=$(curl -s -X POST "$BASE_URL/auth/token" \
  -H "Content-Type: application/json" \
  -d '{"username":"dispatcher1","password":"dispatcher123"}' | jq -r '.access_token')

MASTER_TOKEN=$(curl -s -X POST "$BASE_URL/auth/token" \
  -H "Content-Type: application/json" \
  -d '{"username":"master1","password":"master123"}' | jq -r '.access_token')

echo "Dispatcher token: ${DISPATCHER_TOKEN:0:30}..."
echo "Master token: ${MASTER_TOKEN:0:30}..."

echo ""
echo "=== Step 2: Create a request ==="

REQUEST=$(curl -s -X POST "$BASE_URL/dispatcher/requests" \
  -H "Authorization: Bearer $DISPATCHER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "client_name": "Race Test Client",
    "phone": "+49-000-000000",
    "address": "Test Street 1, Frankfurt",
    "problem_text": "Testing concurrent access"
  }')

REQUEST_ID=$(echo "$REQUEST" | jq -r '.id')
echo "Created request ID: $REQUEST_ID"
echo "$REQUEST" | jq .

echo ""
echo "=== Step 3: Get master1's user id (decode JWT) ==="

# Simple base64 decode of JWT payload (not secure, for demo only)
MASTER_ID=$(echo "$MASTER_TOKEN" | cut -d. -f2 | base64 -d 2>/dev/null | jq -r '.sub')
echo "Master ID: $MASTER_ID"

echo ""
echo "=== Step 4: Assign master to request ==="

curl -s -X PATCH "$BASE_URL/dispatcher/requests/$REQUEST_ID/assign" \
  -H "Authorization: Bearer $DISPATCHER_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"master_id\": $MASTER_ID}" | jq .

echo ""
echo "=== Step 5: RACE CONDITION TEST — two concurrent take requests ==="
echo "    Both are fired simultaneously. Only one must return 200, the other 409."
echo ""

# Fire two concurrent requests using bash background processes
RESPONSE1_FILE=$(mktemp)
RESPONSE2_FILE=$(mktemp)

curl -s -o "$RESPONSE1_FILE" -w "%{http_code}" \
  -X PATCH "$BASE_URL/master/requests/$REQUEST_ID/take" \
  -H "Authorization: Bearer $MASTER_TOKEN" &
PID1=$!

curl -s -o "$RESPONSE2_FILE" -w "%{http_code}" \
  -X PATCH "$BASE_URL/master/requests/$REQUEST_ID/take" \
  -H "Authorization: Bearer $MASTER_TOKEN" &
PID2=$!

# Wait for both and capture exit codes (HTTP status in stdout)
CODE1=$(wait $PID1; cat "$RESPONSE1_FILE")
CODE2=$(wait $PID2; cat "$RESPONSE2_FILE")

echo "Request 1 HTTP status body:"
cat "$RESPONSE1_FILE" | jq . 2>/dev/null || cat "$RESPONSE1_FILE"
echo ""
echo "Request 2 HTTP status body:"
cat "$RESPONSE2_FILE" | jq . 2>/dev/null || cat "$RESPONSE2_FILE"
echo ""

rm -f "$RESPONSE1_FILE" "$RESPONSE2_FILE"

echo ""
echo "=== Step 6: Verify final state ==="

curl -s "$BASE_URL/dispatcher/requests?status=in_progress" \
  -H "Authorization: Bearer $DISPATCHER_TOKEN" | jq .

echo ""
echo "=== Step 7: List dispatcher requests ==="

curl -s "$BASE_URL/dispatcher/requests" \
  -H "Authorization: Bearer $DISPATCHER_TOKEN" | jq .

echo ""
echo "=== Step 8: Complete the request (master) ==="

curl -s -X PATCH "$BASE_URL/master/requests/$REQUEST_ID/complete" \
  -H "Authorization: Bearer $MASTER_TOKEN" | jq .

echo ""
echo "=== Done ==="
