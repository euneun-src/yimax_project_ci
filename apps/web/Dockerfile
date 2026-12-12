FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY static /usr/share/nginx/html/static
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/health || exit 1
