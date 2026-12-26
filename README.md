# RoadResQ response dashboard

A responsive incident coordination MVP served as a static website in Nginx.

## Included flows

- Overview dashboard with priority incidents and a stylized response-area map
- Incident reporting form with type, location, priority, people involved, and notes
- Incident search and status filters
- Assign, resolve, and reopen actions
- Responder roster and add-responder flow
- Activity timeline
- Browser-local persistence using localStorage

This is a front-end demo. Data is stored only in the current browser and is not shared with an operations team. It does not contact emergency services, provide live GPS, dispatch responders, or provide a real map. For an immediate emergency, contact local emergency services.

## Deploy to Render

The repository root contains the Dockerfile expected by the existing Render service. Commits to main trigger Render's automatic deploy. The container listens on Render's PORT environment variable.

## Run locally with Docker

From the repository root:

```sh
docker build -t roadresq .
docker run --rm -p 10000:10000 roadresq
```

Then open http://localhost:10000.
