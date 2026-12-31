# Security

`terminus serve` runs a small HTTP service for OpenRefine. It listens on 127.0.0.1 only,
answers read-only GET requests, keeps no state and makes no network calls. It has no
authentication, so do not expose it beyond your own machine.

Please report a vulnerability privately to denis@epistemeresearchstudio.com rather than
in a public issue. You will get an answer within a week.
