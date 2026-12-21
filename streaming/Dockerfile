# NGINX compiled with the RTMP module: serves MP4s over HTTP (progressive) and RTMP,
# and reverse-proxies everything else to the Flask catalogue.
FROM ubuntu:22.04 AS build
ARG NGINX_VERSION=1.26.2
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential git wget ca-certificates libpcre3-dev libssl-dev zlib1g-dev \
 && git clone --depth 1 https://github.com/arut/nginx-rtmp-module.git /tmp/rtmp \
 && wget -qO- https://nginx.org/download/nginx-${NGINX_VERSION}.tar.gz | tar xz -C /tmp \
 && cd /tmp/nginx-${NGINX_VERSION} \
 && ./configure --prefix=/usr/local/nginx --add-module=/tmp/rtmp --with-http_ssl_module \
 && make -j"$(nproc)" && make install

FROM ubuntu:22.04
RUN apt-get update && apt-get install -y --no-install-recommends libpcre3 libssl3 zlib1g gettext-base \
 && rm -rf /var/lib/apt/lists/* && mkdir -p /var/media/mp4 /var/log/nginx
COPY --from=build /usr/local/nginx /usr/local/nginx
COPY nginx.conf.template /etc/nginx/nginx.conf.template
# FLASK_UPSTREAM is substituted at start-up, e.g. "catalogue:5000" or "10.0.0.5:5000"
ENV FLASK_UPSTREAM=catalogue:5000
EXPOSE 80 1935
CMD ["/bin/sh", "-c", "envsubst '$FLASK_UPSTREAM' < /etc/nginx/nginx.conf.template > /usr/local/nginx/conf/nginx.conf && exec /usr/local/nginx/sbin/nginx -g 'daemon off;'"]
