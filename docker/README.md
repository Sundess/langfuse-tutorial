# Self-hosted Langfuse

`docker-compose.yml` is the official file from the Langfuse repo. `.env` (copy it from
`.env.example`) sets the headless-init variables, so on first start you get:

| What           | Value                    |
|----------------|--------------------------|
| UI             | http://localhost:3000    |
| Login          | admin@example.com / password123 |
| Project        | ShopBot                  |
| Public key     | pk-lf-local-learning     |
| Secret key     | sk-lf-local-learning     |

```bash
cd docker
docker compose up -d        # first start pulls ~2-3 GB of images
docker compose logs -f langfuse-web   # wait for "Ready"
docker compose down         # stop (data is kept in volumes)
docker compose down -v      # stop AND wipe all data
```

The passwords in this file are the defaults marked `# CHANGEME`. Fine on your laptop,
not for anything exposed to a network.
