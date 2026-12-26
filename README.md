# RoadResQ response dashboard

A responsive incident coordination MVP served as a static website in Nginx.

## Included flows

- Overview dashboard with priority incidents and a stylized response-area map
- Incident reporting form with type, location, priority, people involved, and notes
- Incident search and status filters
- Assign, resolve, and reopen actions
- Responder roster and add-responder flow
- Activity timeline
- Browser-local persistence using `localStorage`

This is a front-end demo. Data is stored only in the current browser and is not shared with an operations team. It does not contact emergency services, provide live GPS, dispatch responders, or provide a real map. For an immediate emergency, contact local emergency services.

## Deploy to the current Render service

The existing Render service is configured for Docker and expects `./Dockerfile` at the repository root. Copy the contents of this folder into the root of the `RoadResQ` Git repository, commit and push them to its `main` branch, and Render's automatic deploy will start. The Dockerfile listens on Render's `PORT` environment variable.

The Render service currently points at `https://github.com/sgmounash/RoadResQ`, whose `main` branch only contains the original README. The app cannot become live until these files are pushed to that repository (or the service is pointed at another repository containing them).

## Run locally with Docker

From this folder:

```sh
docker build -t roadresq .
docker run --rm -p 10000:10000 roadresq
```

Then open `http://localhost:10000`.
