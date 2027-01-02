<h1 align="center">MQTT JMeter Framework</h1>

<p align="center"><strong>MQTT smoke tests. Performance dashboards. Detailed sample reports.</strong></p>

<p align="center">
  <img alt="Java 21" src="https://img.shields.io/badge/Java-21-orange">
  <img alt="JMeter 5.6.3" src="https://img.shields.io/badge/JMeter-5.6.3-blue">
  <img alt="Maven 3.9 or later" src="https://img.shields.io/badge/Build-Maven%203.9%2B-C71A36">
  <a href="https://github.com/PrashanthBandela/mqtt-jmeter-framework/actions/workflows/jmeter-tests.yml"><img alt="JMeter tests" src="https://github.com/PrashanthBandela/mqtt-jmeter-framework/actions/workflows/jmeter-tests.yml/badge.svg"></a>
  <a href="https://prashanthbandela.github.io/mqtt-jmeter-framework/"><img alt="GitHub Pages report" src="https://img.shields.io/badge/GitHub%20Pages-Report-222?logo=github"></a>
</p>

<div align="center">

### [View the live JMeter reports](https://prashanthbandela.github.io/mqtt-jmeter-framework/)

</div>

---

The Pages link works after the workflow has successfully deployed a report.

---

## Software used and installation

| Software | What it does here | Install |
| --- | --- | --- |
| Java 21 JDK | Runs Maven, JMeter, and the temporary ActiveMQ broker. | Install a JDK from [Eclipse Temurin](https://adoptium.net/temurin/releases/), set `JAVA_HOME`, and add its `bin` folder to `PATH`. |
| Apache Maven 3.9+ | Builds the project, downloads JMeter and its plugin, and manages the local broker lifecycle. | Follow the [Maven installation guide](https://maven.apache.org/install.html), add Maven's `bin` folder to `PATH`, then verify with `mvn -version`. |
| Apache JMeter 5.6.3 | Executes the MQTT test plans and generates dashboard results. | Maven downloads it during the first build. For optional GUI use, download it from the [JMeter site](https://jmeter.apache.org/download_jmeter.cgi) and install the XMeter plugin as described under [JMeter GUI](#jmeter-gui). |
| Apache Ant (optional) | Generates the additional detailed HTML sample reports from JTL results. | Install from the [Ant site](https://ant.apache.org/bindownload.cgi) and add its `bin` folder to `PATH`; verify with `ant -version`. |

Install Java and Maven first, open a new terminal, and confirm `java -version`
and `mvn -version` work. Then run `mvn clean verify` from this project directory.
You do not need a separate JMeter install for Maven test runs.

---

## MQTT for beginners

MQTT is a lightweight messaging protocol often used by IoT devices and
applications to exchange events. Instead of sending a message directly to
another device, clients communicate through a server called a **broker**.

| Term | Meaning | Example in this project |
| --- | --- | --- |
| Client | An application or device connected to a broker. A client can publish, subscribe, or do both. | Two JMeter threads act as separate clients. |
| Broker | The server that receives published messages and routes them to matching subscribers. | A temporary local ActiveMQ broker or the public EMQX broker. |
| Topic | A named channel used to route messages. | `smoke/<runId>` |
| Publisher | A client that sends a message to a topic. | Client 2 sends `ping-<runId>`. |
| Subscriber | A client that asks the broker for messages on a topic. | Client 1 subscribes to the same topic. |
| Payload | The contents of a message. | `ping-<runId>` |
| QoS | Quality of Service: the delivery guarantee requested for a message. | QoS 1 means delivery at least once; duplicates are possible. |

For example, a temperature sensor could publish `22.5` to a
`home/living-room/temperature` topic. An application subscribed to that topic
receives the message from the broker. The publisher does not need to know
which subscribers are listening.

### Why are there two client IDs?

Both the local and public tests create two separate MQTT connections:
**Client 1 subscribes** and **Client 2 publishes**. Log entries such as
`clientId='smoke_c2444d07ad814e518'` identify individual connections, not
different brokers. Generated IDs change between runs; use the JMeter thread
and sampler names to distinguish the subscriber from the publisher.

The test checks the complete path: **publisher → broker → subscriber →
payload assertion**. MQTT permits one client to publish and subscribe, but
two clients simulate communication between separate devices.

Each simultaneously connected client must have a unique ID on the same
broker. If a second client connects successfully with an ID already in use,
the broker disconnects the existing client. Distinct generated IDs avoid
that collision. Client IDs identify connections; the shared topic
`smoke/<runId>` determines where the message is delivered.

### Local and public brokers

- **Local ActiveMQ broker:** Maven starts a temporary, in-memory broker on
  `127.0.0.1` using an available port and stops it after the test. It is
  useful for repeatable testing without an external broker. The broker and
  its in-memory data do not persist after it stops.
- **Public EMQX broker:** EMQX operates a broker shared over the internet.
  The public profile tests communication with an external service at
  `broker.emqx.io:8883`; it requires network access and can be affected by
  the broker or network being unavailable.

Both plans use MQTT 3.1.1, clean sessions, QoS 1, and a non-retained message.
A clean session avoids reusing previous session state; a non-retained message
is not saved by the broker as the topic's latest retained message for future
subscribers. Each run uses a UUID in its topic and payload to reduce
interference between runs.

**Public broker warning:** Anyone using the public broker may subscribe to
topics and read messages. XMeter 2.0.2 uses TLS but does not verify the broker
certificate, so it cannot reliably authenticate the server. Use only
anonymous, synthetic data; never send credentials or private information.

### More about the public EMQX broker

EMQX is broker software, not the MQTT protocol itself. Its
[free public broker](https://www.emqx.com/en/mqtt/public-mqtt5-broker) is an
already-running service for learning, prototyping and testing. You do not
install or start it on your computer.

| Setting | What this project uses |
| --- | --- |
| Server | `broker.emqx.io` |
| Port | `8883` |
| Transport | MQTT over TLS |
| MQTT version | 3.1.1 |
| Authentication | Anonymous; no username or password configured |
| Topic | `smoke/<runId>`, with a new UUID for each run |

Run the public test from this project's root:

```powershell
mvn -Ppublic clean verify
```

JMeter opens two connections to EMQX. Client 1 subscribes to the run's topic.
Client 2 publishes its payload, and EMQX forwards the message to Client 1.
JMeter checks the payload; EMQX does not decide whether the test passes.
Afterward, JMeter disconnects its clients, but the public broker keeps running.

A topic is a routing name, not a private mailbox or password. A random topic
reduces accidental collisions but does not stop another user from subscribing
to it. Do not use this shared service for confidential messages, production
dependencies or heavy load testing. Connection failures can come from DNS,
firewalls, blocked outbound port 8883, internet connectivity or the service
itself.

### Starting the local ActiveMQ broker

**Recommended: let Maven manage it.** With JDK 21+ and Maven 3.9+ available,
run this command from the directory containing this project's `pom.xml`:

```powershell
mvn clean verify
```

You do not need to download ActiveMQ separately or start another terminal.
The default `local` profile performs the following lifecycle:

1. Select an available local port and pass it to the test plan.
2. Start ActiveMQ Classic 6.4.1 with an MQTT listener on `127.0.0.1`.
3. Run the subscriber and publisher against that listener.
4. Stop the broker after the test, then check the recorded results.

#### Where this is configured in `pom.xml`

| Lines | Configuration | Purpose |
| --- | --- | --- |
| [20-23](pom.xml#L20-L23) | `local` profile and `activeByDefault` | Enables the local setup when no other profile is selected. |
| [35-40](pom.xml#L35-L40) | `reserve-mqtt-port` | Selects an available port and stores it in `mqtt.local.port`. |
| [45-47](pom.xml#L45-L47) | `activemq-maven-plugin` version `6.4.1` | Provides the broker start and stop goals. |
| [55-58](pom.xml#L55-L58) | Broker configuration | Uses `127.0.0.1:${mqtt.local.port}`, disables persistence and JMX, and runs the broker asynchronously within Maven. |
| [61-64](pom.xml#L61-L64) | `start-local-broker` | Starts the broker during `pre-integration-test`. |
| [66-69](pom.xml#L66-L69) | `stop-local-broker` | Stops the broker during `post-integration-test`. |
| [76-78](pom.xml#L76-L78) | JMeter `propertiesUser` | Passes the selected port to the JMeter plan. |

Look for `Started the ActiveMQ Broker`, `MQTT Connect`, and
`Stopped the ActiveMQ Broker` in Maven's output. This broker is temporary,
uses memory rather than persistent message storage, and does not configure a
web administration console. It is not left running for later GUI use.
The first run still needs network access to download Maven dependencies.

**Optional: run a standalone broker for GUI experiments.** Download an
[ActiveMQ Classic binary distribution](https://activemq.apache.org/components/classic/download/)
and follow its Java requirements and
[startup instructions](https://activemq.apache.org/components/classic/documentation/getting-started).
On Windows, extract the ZIP, open PowerShell in the extracted ActiveMQ
directory, and start it with:

```powershell
.\bin\activemq.bat
```

Before starting, check `conf\activemq.xml` for an MQTT transport connector.
For local-only experiments, its listener URI should use
`mqtt://127.0.0.1:1883`; modify the existing MQTT connector rather than adding
a duplicate. Keep the broker's authentication and other security settings
appropriate for your environment. The current JMeter local plan does not
supply broker credentials.

Once it is listening, open `mqtt-local.jmx` in JMeter with the XMeter plugin
installed. Outside Maven, that plan defaults to `127.0.0.1:1883`. Stop a
foreground broker with `Ctrl+C` when finished. This separately installed
broker is independent of the temporary broker created by `mvn clean verify`;
the Maven command still starts its own broker on a random port.

---

## Architecture

### 1. Running the framework

```mermaid
flowchart TD
    Start["Developer or CI"]
    Maven["Maven<br/>Select local or public profile"]
    JMeter["JMeter + XMeter plugin<br/>Run the selected MQTT plan"]
    Check["Two MQTT clients<br/>Publish, receive and check a message"]
    Results["Save CSV, XML and logs"]
    Reports["View reports<br/>JMeter dashboard + Ant sample report"]
    Start --> Maven --> JMeter --> Check --> Results --> Reports
```

Only one plan and one broker are used per Maven run:

| Profile | Broker used |
| --- | --- |
| Local (default) | Maven starts and stops ActiveMQ at `127.0.0.1` on a random port. |
| Public | JMeter connects to the existing EMQX broker at `broker.emqx.io:8883`. |

### 2. How the message travels

Both clients connect first. Client 1 subscribes to `smoke/<runId>` before
Client 2 sends its message. The message then follows this path:

```mermaid
flowchart TD
    Publisher["Client 2: Publisher<br/>Sends ping-runId"]
    Broker["Selected MQTT broker<br/>Routes the message by topic"]
    Subscriber["Client 1: Subscriber<br/>Receives the message"]
    Assertion["JMeter assertion<br/>Checks the expected payload"]
    Publisher -->|"Publish to smoke/runId"| Broker
    Broker -->|"Deliver to matching subscriber"| Subscriber
    Subscriber --> Assertion
```

The clients do not send messages directly to each other. The broker sits
between them. Both clients disconnect after their work finishes.
JMeter uses XMeter samplers for connect, subscribe, publish and disconnect;
a sampler is a test step that records a result.

### 3. Combined architecture

This complete view brings together Maven, both MQTT clients, the broker
options and report generation.

```mermaid
flowchart TD
    Dev["Developer or CI"] --> Maven["Maven: select local or public profile"]
    Maven --> Plugin["JMeter Maven plugin"]
    Plugin --> Plan["Selected MQTT JMeter test plan"]
    Plan --> Subscriber["Client 1: subscriber"]
    Plan --> Publisher["Client 2: publisher"]
    Maven -. "starts and stops for local profile" .-> Local["Local ActiveMQ broker<br/>127.0.0.1: random port"]
    Public["Public EMQX broker<br/>broker.emqx.io:8883"]
    Subscriber -- "subscribe to topic" --> Local
    Publisher -- "publish payload" --> Local
    Local -- "forward matching message" --> Subscriber
    Subscriber -. "subscribe in public profile" .-> Public
    Publisher -. "publish in public profile" .-> Public
    Public -. "forward matching message" .-> Subscriber
    Plan --> Results["CSV and XML results, logs"]
    Results --> Dashboard["JMeter dashboard"]
    Results --> Ant["Ant sample report"]
```

Only one broker and one plan are used per Maven run. The solid broker paths
show the local profile; the dotted broker paths show the public profile.

### Detailed test sequence (original diagram)

<details>
<summary>Expand the original test sequence</summary>

```mermaid
sequenceDiagram
    participant M as Maven / JMeter
    participant S as Client 1: Subscriber
    participant B as Selected broker
    participant P as Client 2: Publisher
    M->>S: Start subscriber thread
    M->>P: Start publisher thread
    S->>B: Connect
    P->>B: Connect
    Note over S,P: Synchronize both threads
    S->>B: Subscribe to smoke/runId (QoS 1)
    Note over P: Wait briefly for subscription
    P->>B: Publish ping-runId (QoS 1)
    B-->>S: Forward message for matching topic
    S->>M: Check received payload
    S->>B: Disconnect
    P->>B: Disconnect
    M->>M: Save results and generate dashboard
```

</details>

The publisher waits one second locally or three seconds publicly to give the
subscription time to register; this delay is not a guarantee. The subscriber
waits up to five seconds locally or 15 seconds publicly. The assertion checks
the expected payload (including a newline added by XMeter's debug response).
If a connection, message delivery or assertion fails, Maven reports a failed
test. The local broker is stopped after the test.

---

## Running

Run these commands from the directory containing this `pom.xml` with Maven
3.9+ and JDK 21 or newer. Maven downloads JMeter and verifies the SHA-256
checksum of the XMeter 2.0.2 plugin before installing it in JMeter's `lib/ext`.
No Docker daemon, installed broker, credentials, or local JARs are required.

| Command | JMeter plan | Broker |
| --- | --- | --- |
| `mvn clean verify` | `mqtt-local.jmx` | Temporary, in-memory ActiveMQ on a random port on `127.0.0.1` |
| `mvn -Ppublic clean verify` | `mqtt-public.jmx` | [Public EMQX broker](https://www.emqx.com/en/mqtt/public-mqtt5-broker) at `ssl://broker.emqx.io:8883` |

Each command runs only the selected plan from `src/test/jmeter`. Both plans
use native XMeter samplers and two MQTT 3.1.1 clients with clean sessions:

1. Both threads run **MQTT Connect** and meet at a Synchronizing Timer.
2. Client 1 runs **MQTT Subscribe** on `smoke/${runId}` at QoS 1. Client 2
   waits briefly for the subscription, then runs **MQTT Publish** to send
   one non-retained QoS 1 message. Each run uses a new UUID.
3. A Response Assertion checks the exact payload, including the newline
   XMeter appends in debug mode. An empty subscription fails after the
   receive window (5 seconds locally, 15 seconds publicly).
4. Both threads run **MQTT Disconnect**. Maven stops the local broker.

Sample names in the CSV, dashboard and Ant report identify the broker,
operation and client. For the local plan, they are:

| Sample name | Purpose |
| --- | --- |
| `Local MQTT Connect - Client 1` | Connect the subscriber to the broker. |
| `Local MQTT Connect - Client 2` | Connect the publisher to the broker. |
| `Local MQTT Subscribe - Client 1 (Subscriber)` | Receive the message and verify its payload. |
| `Local MQTT Publish - Client 2 (Publisher)` | Send the message to the topic. |
| `Local MQTT Disconnect - Client 1` | Close the subscriber's connection. |
| `Local MQTT Disconnect - Client 2` | Close the publisher's connection. |

The public plan uses the same labels with `Public` instead of `Local`.
Client numbers in the connect and disconnect names are resolved at runtime.

The public profile needs outbound TCP port 8883.

Maven fails on a failed sample or empty results. Check
`target/jmeter/results/<plan>.csv` and `target/jmeter/logs/<plan>.jmx.log`
before running `clean` again, where `<plan>` is `mqtt-local` or `mqtt-public`.

---

## Sending and verifying a message

The local and public plans use the same message format and verification.
JMeter generates a shared `runId` for the plan using `${__UUID}`. This value
is different from the individual clients' connection IDs.

### Sample message body

For an example `runId` of `27488d89-d479-4791-a96e-936aa38e283b`:

| Field | Example |
| --- | --- |
| Topic | `smoke/27488d89-d479-4791-a96e-936aa38e283b` |
| Published payload | `ping-27488d89-d479-4791-a96e-936aa38e283b` |
| Format | Plain text, not JSON |
| QoS | 1 (at least once) |
| Retained | No |

Client 2's **MQTT Publish** sampler sends the following message body:

```text
ping-27488d89-d479-4791-a96e-936aa38e283b
```

In the JMX, `mqtt.topic_name` is `smoke/${runId}` and
`mqtt.message_to_sent` is `ping-${runId}`. JMeter substitutes the actual
run ID before publishing. The topic routes the message; it is not part of
the payload.

### How receipt is verified

1. Client 1's **MQTT Subscribe** sampler subscribes to the same topic. Client 2
   waits briefly to allow the subscription to register, then publishes.
2. The broker forwards the message to Client 1. The subscriber collects
   messages for five seconds locally or 15 seconds publicly.
3. With `mqtt.debug_response=true`, XMeter records received payloads in the
   subscriber's response data and appends a newline after each message.
4. The **Received the published payload** Response Assertion compares the
   entire response data with `ping-${runId}` followed by one newline. This
   is an exact equality check, not a substring or regular-expression match.

For the example above, the expected response data is shown below using
`\n` to represent a single newline character, not a literal backslash and `n`:

```text
ping-27488d89-d479-4791-a96e-936aa38e283b\n
```

The publisher does **not** add this newline to the MQTT message; XMeter adds
it when displaying the received payload. In the JMX assertion, `&#10;`
represents that newline.

| Subscriber response | Outcome |
| --- | --- |
| Expected payload plus one newline | Pass |
| No message received during the collection window | Fail |
| Different payload or another run's ID | Fail |
| Multiple recorded messages, including duplicates | Fail: the combined response is not exactly the expected single message |

QoS 1 allows duplicates, but this smoke test deliberately expects exactly one
recorded payload. A successful publish alone is not proof of receipt: the
subscriber's payload assertion is the end-to-end check. Any failed sample
causes Maven's results check to fail the build.

To inspect the evidence, open the Ant sample report, expand **Local MQTT
Subscribe - Client 1 (Subscriber)** (or the corresponding **Public** sample),
and review its response data and assertion failure details.
The XML JTL also contains the captured payload and assertion results; the
CSV results and native dashboard show sample success or failure.

---

## Reports

Maven also generates the native JMeter dashboard at
`target/jmeter/reports/<plan>/index.html`, with latency, throughput,
percentiles and error statistics. Each plan writes detailed XML samples to
`target/jmeter/bin/<plan>.jtl`. For the matching Ant HTML report, install
Apache Ant and run from the project root in a Bash-compatible shell after
the Maven run, including if samples failed:

```bash
mkdir -p target/jmeter/ant-reports
cp report/build.xml report/jmeter-results-detail-report_21.xsl report/*.jar report/*.png target/jmeter/ant-reports/
cp target/jmeter/bin/*.jtl target/jmeter/ant-reports/
cd target/jmeter/ant-reports
for result in *.jtl; do ant "-Dtest=${result%.jtl}"; done
```

Open `target/jmeter/ant-reports/<plan>.html` to inspect sample outcomes,
timings, assertions and captured data. Run `mvn clean verify` before
regenerating reports to avoid stale results. A smoke test has very few samples;
its performance statistics are not a load-test benchmark.

**Public-report warning:** XML JTLs and Ant reports can contain MQTT message
payloads, request/response data and failure details. GitHub Pages may be
public, and workflow artifacts are accessible to repository users. Never
publish credentials, sensitive data or private broker responses.

---

## GitHub Actions

Run [JMeter tests](.github/workflows/jmeter-tests.yml) manually from the
Actions tab. Every run tests **both local and public brokers** in independent
parallel jobs; a failure in one does not cancel the other. Each job uploads
its available results, even after a test failure.

A single report job combines both brokers' results, generates Ant reports
and uploads `jmeter-results`. On the default branch, it uploads one combined
Pages artifact containing both brokers' available dashboards and sample
reports. The artifact name includes the workflow run ID and attempt number;
the deployment job uses that exact name to avoid ambiguous duplicate
`github-pages` artifacts, including after reruns.

The latest deployment replaces the previous published site. Reports can be
published after test failures, and unavailable report types are identified
on the landing page. Enable **Settings → Pages → Source: GitHub Actions**
before the first deployment.

If the JMeter tests badge is broken because the GitHub repository is empty,
commit and push the project to the default branch, then run the workflow from
the Actions tab so the badge can show its status.

---

## JMeter GUI

For a standalone JMeter installation, install **MQTT Protocol Samplers**
(`mqtt-xmeter` 2.0.2) with Plugins Manager and restart JMeter before opening
either JMX. Alternatively, copy the `mqtt-xmeter-2.0.2-jar-with-dependencies.jar`
created in `target` by `mvn validate` to JMeter's `lib/ext` and restart.
Install only one copy. Outside Maven the local plan expects a broker on
`127.0.0.1:1883`; use `-Jmqtt.local.port=...` to select a different port.

---

## GitLab CI

Use this folder as the root of a standalone GitLab repository. The included
`.gitlab-ci.yml` runs the local test on each pipeline and offers the public
test as a manual job. Both jobs retain results, logs, dashboards and XML JTLs
for one week, including when tests fail.
