FROM --platform=linux/amd64 docker.io/alpine:3.25.1 AS fishnet-builder-amd64
WORKDIR /fishnet
COPY sde-external-10.17.0-2026-12-02-lin /opt/sde-external
COPY config-amd64.toml /usr/local/cargo/config.toml
RUN apk --no-cache add git make curl gcc gcompat clang compiler-rt llvm rustup sccache
ENV CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:$PATH
RUN rustup-init -y --no-modify-path --profile minimal --default-toolchain 1.101.0 --target x86_64-unknown-linux-musl
RUN cargo install --locked cargo-auditable
ENV COMP=clang \
    LDFLAGS=-static \
    SDE_PATH="/opt/sde-external/sde64 -future"

FROM --platform=linux/amd64 fishnet-builder-amd64 AS fishnet-builder-test-amd64
RUN git clone https://github.com/official-stockfish/Stockfish.git
WORKDIR Stockfish/src
RUN make net
RUN make ARCH=x86-64-avx512icl COMP=$COMP RUN_PREFIX="$SDE_PATH --" profile-build -j

FROM --platform=linux/arm64 docker.io/alpine:3.25.1 AS fishnet-builder-arm64
WORKDIR /fishnet
COPY config-arm64.toml /usr/local/cargo/config.toml
RUN apk --no-cache add git make curl gcc clang compiler-rt llvm rustup sccache
ENV CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:$PATH
RUN rustup-init -y --no-modify-path --profile minimal --default-toolchain 1.101.0 --target aarch64-unknown-linux-musl
RUN cargo install --locked cargo-auditable
ENV COMP=clang \
    LDFLAGS=-static

ARG TARGETARCH
FROM fishnet-builder-${TARGETARCH}
