#!/bin/bash
set -e

# Build delegation library
cd ../../libs/ts/delegation
npm install
npm run build

# Copy delegation library to web-app
cd ../../../apps/web-app
rm -rf node_modules/@cyphera/delegation
mkdir -p node_modules/@cyphera
cp -r ../../libs/ts/delegation node_modules/@cyphera/delegation

# Run tests
npm run test:ci

# Build the app
npm run build