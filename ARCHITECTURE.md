# MeetUpIO (Midway) — Architecture

## System architecture

```mermaid
flowchart LR
    subgraph Client["Browser (mobile-first)"]
        UI["Next.js 14 App Router<br/>/ · /e/[slug] · /e/[slug]/results"]
        RQ["TanStack Query + Axios<br/>localStorage (joined/declined)"]
        UI --- RQ
    end

    subgraph Vercel["Vercel"]
        FE["Frontend<br/>meet-up-io.vercel.app"]
    end

    subgraph Render["Render (render.yaml)"]
        API["FastAPI + Uvicorn<br/>/api/events · /api/locations · /health"]
        SVC["Services<br/>algorithm_service (overlap + Weiszfeld median)<br/>places_service"]
        API --> SVC
    end

    DB[("Supabase Postgres<br/>events · participants<br/>availabilities · locations")]
    GP["Google Places<br/>Nearby Search API"]
    SEED["scripts/locations_data.json<br/>auto-seeded on startup"]

    RQ -->|HTTPS REST/JSON| API
    FE -.serves.-> UI
    API -->|SQLModel + asyncpg| DB
    SVC -->|httpx, centroid lat/lng| GP
    SEED -.-> API
```

## Use cases

```mermaid
flowchart LR
    Host((Host))
    Guest((Guest))
    Places[[Google Places]]

    subgraph Midway
        UC1(Create event)
        UC2(Share invite link)
        UC3(Join: pick hours + location)
        UC4(Decline invite)
        UC5(Search locations - autocomplete)
        UC6(View results)
        UC7(Best overlap time)
        UC8(Fair-middle location)
        UC9(Venue suggestions)
        UC10(Confirm plan - NOT BUILT)
    end

    Host --> UC1 --> UC2
    Host --> UC3
    Guest --> UC3
    Guest --> UC4
    UC3 -.include.-> UC5
    Host --> UC6
    Guest --> UC6
    UC6 -.include.-> UC7
    UC6 -.include.-> UC8
    UC6 -.include.-> UC9
    UC9 --- Places
    Host -.-> UC10
```

## Results sequence

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant D as Postgres
    participant G as Google Places
    B->>A: GET /api/events/{slug}/results
    A->>D: event, active participants, availabilities
    A->>A: find_overlap() + geometric median
    A->>G: nearby restaurants at median
    G-->>A: venues (or error → static fallback)
    A-->>B: time, location, venues, count
```
