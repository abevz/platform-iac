FROM golang:1.27.2-trixie@sha256:47667934874913a449b96faa7ef4777fa285d9ec29126ee80ed61c45b7cccf0e AS base

FROM base AS build

RUN apt-get update -qq \
    && apt-get install -y --no-install-recommends ca-certificates python3-venv unzip \
    && rm -rf /var/lib/apt/lists/*

# Install the ruleset selected by .tflint.hcl.
# Source: terraform-linters/tflint-ruleset-aws v0.28.0/checksums.txt.
RUN set -eu; \
    curl --fail --silent --show-error --location \
      https://github.com/terraform-linters/tflint-ruleset-aws/releases/download/v0.28.0/tflint-ruleset-aws_linux_amd64.zip \
      --output /tmp/ruleset.zip; \
    echo 'f099944a68e464665dfd4067b663ff6c68229b703d5dff9faea789d3974b078a  /tmp/ruleset.zip' | sha256sum --check --strict; \
    unzip -p /tmp/ruleset.zip tflint-ruleset-aws > /tmp/tflint-ruleset-aws; \
    echo '9834b583584566bb72874afca0c184e833c5a22ea8193f170325b53a2efe88fe  /tmp/tflint-ruleset-aws' | sha256sum --check --strict; \
    install -D -m 0755 /tmp/tflint-ruleset-aws \
      /root/.tflint.d/plugins/github.com/terraform-linters/tflint-ruleset-aws/0.28.0/tflint-ruleset-aws; \
    rm /tmp/tflint-ruleset-aws /tmp/ruleset.zip

ENV PATH="/opt/ci/venv/bin:${PATH}" \
    ANSIBLE_COLLECTIONS_PATH=/opt/ci/collections \
    PRE_COMMIT_HOME=/opt/ci/pre-commit

COPY tools/ci/install-tools.py tools/ci/toolchain.json tools/ci/requirements.txt /tmp/ci/
RUN python3 -m venv /opt/ci/venv \
    && pip install --no-cache-dir --disable-pip-version-check -r /tmp/ci/requirements.txt \
    && python3 /tmp/ci/install-tools.py --directory /opt/ci/bin

COPY config/requirements.yml /opt/ci/inputs/collections.yml
RUN ansible-galaxy collection install -p "$ANSIBLE_COLLECTIONS_PATH" \
      -r /opt/ci/inputs/collections.yml \
    && ansible-galaxy collection install -p "$ANSIBLE_COLLECTIONS_PATH" ansible.posix:2.2.2

# Pre-commit uses absolute paths in its database and hook environments.
COPY .pre-commit-config.yaml /opt/ci/inputs/
RUN git init -q /tmp/ci-hooks \
    && cd /tmp/ci-hooks \
    && pre-commit install-hooks -c /opt/ci/inputs/.pre-commit-config.yaml

FROM base

RUN apt-get update -qq \
    && apt-get install -y --no-install-recommends age ca-certificates jq python3 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build /opt/ci/ /opt/ci/
COPY --from=build /root/.tflint.d/plugins/ /root/.tflint.d/plugins/
ENV PATH="/opt/ci/venv/bin:/opt/ci/bin:${PATH}" \
    ANSIBLE_COLLECTIONS_PATH=/opt/ci/collections \
    PRE_COMMIT_HOME=/opt/ci/pre-commit
