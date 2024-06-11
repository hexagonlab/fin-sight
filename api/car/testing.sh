#!/bin/bash

ENDPOINT=${1:-"/"}
SLEEP=${2:-"1"}

# Send a request in $SLEEP seconds with a loop
for i in {1..20}; do
    curl -H "X-API-KEY: sk-O5Ag_2l65FkXm8j184Br8w" http://127.0.0.1:8083${ENDPOINT}
    echo 
    sleep $SLEEP
done