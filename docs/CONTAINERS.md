# Reference container

PyPI is the canonical distribution for Agnara's Python libraries. The container
image is one executable reference service for evaluation. You do not need Docker
to use Agnara.

## Run a release

Each release publishes the same image, tagged with its version and no leading
`v`, to GHCR and Docker Hub:

```bash
docker pull ghcr.io/blandskron/agnara:1.1.0
docker pull docker.io/blandskron/agnara:1.1.0
docker run --rm -p 8000:8000 ghcr.io/blandskron/agnara:1.1.0
```

The service listens on port `8000` as the unprivileged `agnara` user and serves
`GET /health`, `GET /orders/{order_id}` and the generated `GET /openapi.json`.

Version tags are immutable release identities. For reproducibility, also pin
the digest the release workflow records:

```bash
docker pull ghcr.io/blandskron/agnara:1.1.0@sha256:<digest>
```

`release.yml` builds the image from the same verified commit as the Python
packages, after they are on PyPI, and attaches BuildKit SBOM and provenance
attestations.

## Try the development build

`edge` is a moving image built only from `develop`. It is not a release, a
version or a compatibility promise. Use it to evaluate current work, never for a
production deployment:

```bash
docker run --rm -p 8000:8000 ghcr.io/blandskron/agnara:edge
```

The `Publish Container Edge` workflow rejects any ref other than
`refs/heads/develop` and reuses the full CI quality gate. It builds and
smoke-tests a credential-free local image, publishes one Linux `amd64`/`arm64`
manifest with SBOM and maximum-mode provenance to both registries, records the
digest and repeats the smoke test on the published Docker Hub image.

## Maintain the registries

Publication needs the `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` Actions secrets.
The GHCR package must stay public for unauthenticated pulls, and its source label
points to `Blandskron/agnara` so GitHub associates the two.
