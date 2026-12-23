# To do

- Decide which `futurize` fixers to use, and keep a file only when its bytecode is unchanged ([findings](docs/futurize-stage1.md)).
- Find why 127 files changed bytecode with the syntax-only fixers.
- Build the 2.7 script that reports syntax tree, scopes and positions as JSON.
- Implement Extract Non-capturing Lambda / IIFE, then Extract Method, then Extract Local Variable 
