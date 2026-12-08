# Extra sections

Any `*.json` file in this folder becomes its own section of the site, with a list
page, one page per item, a link in the main navigation and entries in search.

```json
{
  "title": "Glossary",
  "slug": "glossary",
  "intro": "<p>Words you will meet on this site.</p>",
  "items": [
    {"title": "Bobina", "group": "B", "body": "<p>…</p>", "summary": "optional short line", "url": "optional external link"}
  ]
}
```

`group` is optional and splits the list page under headings. `body` may contain HTML.
