# Local BOINC project

The local server runs in a Debian 13 QEMU/KVM guest. MariaDB stores the queue and
validation state. Apache serves BOINC's scheduler, upload handler and public project
pages. The host forwards HTTP and SSH on loopback only. The Linux app
`atlas_radio` version `1.01` includes the upstream BOINC wrapper and the frozen
Python/NumPy worker. The data server, client programs and validator are all BOINC.

## Use the installed test server

From the repository directory:

```bash
./boinc/local-vm status
./boinc/local-vm start
./boinc/local-vm ssh 'systemctl status atlas-boinc --no-pager'
./boinc/smoke-test atlas_repeat_01 b2ac9a83c4f39c861360
```

Open [the local project](http://127.0.0.1:18640/atlas/). The smoke test needs an
idle test queue and a new work-unit name. It uses two new client data directories,
leaves the first result awaiting its replica, and starts the second computation
only after observing that database state. It writes the two snapshots to
`work/boinc-test/evidence/<name>/`. The clients stop after the test. The server
continues running until `./boinc/local-vm stop`.

To submit work independently of the test clients:

```bash
./boinc/submit-package work/demo/queue b2ac9a83c4f39c861360 atlas_manual_01
./boinc/local-vm ssh 'python3 ~/incoming/inspect-run.py atlas_manual_01'
```

Submission checks the package SHA-256 against the coordinator manifest and
checks it again in the guest before it stages the file. The two replicas share
one staged input. The output template sends the worker's JSON to the server.

## Build and installation

The guest uses BOINC 8.2.15 source at commit
`3422898505b74c637a4b530a94b63be90bdf025b`. Install the server build
dependencies, MariaDB, Apache with PHP, Python 3 tooling, and the Debian BOINC
client in the guest. The wrapper links to `libzip.so.5` on x86-64 Linux.

```bash
sudo apt-get install build-essential pkg-config autoconf automake libtool \
  libmariadb-dev libmariadb-dev-compat libcurl4-openssl-dev libssl-dev \
  libxml2-dev libfcgi-dev libsqlite3-dev libzip-dev nlohmann-json3-dev python3-venv \
  python-is-python3 python3-mysqldb python3-setuptools libpython3.13 apache2 libapache2-mod-php \
  php-mysql php-xml php-gd mariadb-server boinc-client

./boinc/build-server ~/boinc-src
python3 -m venv .venv
.venv/bin/python -m pip install -r boinc/requirements-build.txt
./boinc/build-worker ~/incoming
install -m 0755 ~/boinc-src/samples/wrapper/wrapper__x86_64-pc-linux-gnu ~/incoming/atlas_wrapper_100
cp boinc/{input,output,job,version}.xml ~/incoming/
./boinc/install-project ~/boinc-src ~/incoming
```

The installer is for a dedicated guest using the `atlas` account with sudo
access. It registers a signed app version and starts the scheduler's support
daemons. The test guest retains uploaded files for inspection.

## Validation scope

The quorum is two. BOINC's `sample_bitwise_validator` compares the result files
and chooses a canonical replica when they agree. The inspection tool also checks
the reported input digest and records the uploaded files' SHA-256 digests. This
tests deterministic replay on the two local x86-64 clients. Wider deployment on
different CPU architectures or numerical runtimes needs an equivalence policy
for floating-point scores.

[BOINC wrapper](https://github.com/BOINC/boinc/wiki/WrapperApp) ·
[BOINC job templates](https://github.com/BOINC/boinc/wiki/job-templates) ·
[BOINC validation](https://github.com/BOINC/boinc/wiki/ValidationIntro)

The [verified two-client run](../science/boinc-verification.json) records the
neural worker's input and output digests, the pending state after the first upload,
and the canonical decision after the second client reported. Both clients ran
on one physical x86-64 machine.
