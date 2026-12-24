# KrikBuzz Live — System Architecture



## 1. Overview



KrikBuzz Live is a mobile-first cricket match centre built using React, Django, Django REST Framework, Django Channels, MySQL, Redis, and Celery.



The platform provides:

- Simulated T20 cricket matches.

- REST APIs for authentication, scorecards, predictions, chat, and administration.

- Real-time ball-by-ball WebSocket updates with replay.

- Background AI commentary and match questions.

- Progressive Web App (PWA) support.



## 2. High-Level Architecture



```mermaid

flowchart TB

&#x20;   USER\["Desktop and Mobile Users"]

&#x20;   FRONT\["React + Vite PWA"]

&#x20;   REST\["Django REST APIs"]

&#x20;   WS\["Django Channels WebSockets"]

&#x20;   ENGINE\["Match Engine and Simulator"]

&#x20;   MYSQL\[("MySQL")]

&#x20;   REDIS\[("Redis")]

&#x20;   CELERY\["Celery Worker"]

&#x20;   GROQ\["Groq AI API"]



&#x20;   USER --> FRONT

&#x20;   FRONT --> REST

&#x20;   FRONT <--> WS

&#x20;   REST <--> MYSQL

&#x20;   ENGINE <--> MYSQL

&#x20;   ENGINE --> REDIS

&#x20;   WS <--> REDIS

&#x20;   CELERY --> GROQ

```



## 3. Backend Applications



| Application | Responsibility |

|---|---|

| accounts | User accounts, JWT authentication, roles and password reset |

| matches | Match models, simulator, ball engine, scorecards and WebSocket consumer |

| predictions | Over predictions, locking, scoring and leaderboard |

| chat | Persistent fan chat, rate limiting and moderation |

| ai\_engine | AI commentary, match summaries and database-grounded questions |

| notifications | Wicket notification records |



## 4. Ball Delivery Lifecycle



1\. The simulator calls the ball-delivery engine.

2\. A MySQL transaction locks the match row.

3\. The engine creates the next ball and updates innings data.

4\. Prediction scoring runs when an over is completed.

5\. The transaction commits.

6\. The ball event is published through Redis for WebSocket delivery.

7\. AI commentary is queued as a background task.

8\. Accepted commentary updates the corresponding ball commentary.



AI processing does not block live ball delivery.



## 5. Real-Time Communication



WebSocket endpoint:



`/ws?matchId=demo\&since=<sequence>`



The sequence parameter supports replay from the last received ball. The consumer joins the live event group and retrieves stored events so clients can recover missed updates after reconnecting.



The match sequence number is monotonic and does not reset when the demo match loops.



## 6. Data Model



| Model | Purpose |

|---|---|

| User | User identity, role and authentication |

| Match | Match configuration and simulator state |

| Innings | Runs, wickets, target and batting state |

| Ball | Ordered delivery records and score snapshots |

| Prediction | User predictions for an over |

| PredictionScore | Actual result and awarded points |

| ChatMessage | Persisted fan messages |

| ModerationLog | Chat moderation decisions |

| AICommentary | Background commentary for a ball |

| MatchSummary | Innings summary data |

| Notification | Match notification records |



## 7. Data Consistency



- Ball sequence numbers are unique per match.

- Match updates use database transactions and row locking.

- Predictions are unique per user, match, cycle, innings and over.

- Match cycles distinguish separate runs of the looping demo match.

- Redis handles live event distribution; MySQL remains the persistent source of match data.



## 8. AI Integration



Groq is used for AI-powered commentary, chat moderation and match questions.



The match question feature uses stored match information as its grounding context. Commentary is processed asynchronously, with fallback behaviour if AI generation is unavailable.



AI responses are not used as the source of truth for match scores.



## 9. Deployment Architecture



The application is deployed as a Docker-based service on Render.



- React frontend is built into static assets.

- Django ASGI serves the application and WebSocket connections.

- MySQL stores persistent application data.

- Redis supports Channels, caching and background task infrastructure.

- Celery processes background AI jobs.

- Groq provides external AI inference.



Production configuration is supplied through environment variables.



## 10. Engineering Trade-offs



- MySQL provides durable, transactional match state.

- Redis provides low-latency event distribution without replacing persistent storage.

- A single serialized match-writing path protects ball sequence consistency.

- Background AI processing prevents external model latency from delaying live scoring.

- The PWA provides an offline application shell while cached score data is marked as potentially stale.



## 11. Verification



Backend automated tests: 52 tests passed.



Frontend production build: completed successfully with Vite.







