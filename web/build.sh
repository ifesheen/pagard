#!/bin/sh
# index.html = pagard-story.html wrapped as a standalone page, for any static host or local viewing.
cd "$(dirname "$0")"
{ printf '<!doctype html>\n<html lang="fa">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<style>img{max-width:100%%}[hidden]{display:none!important}</style>\n</head>\n<body>\n'; cat pagard-story.html; printf '\n</body>\n</html>\n'; } > index.html
