# External Monitoring Setup

This guide explains how to integrate with external Prometheus and Grafana instances that monitor multiple applications.

## Overview

When using external monitoring infrastructure, you'll want to:
1. Expose metrics endpoints from your application containers
2. Configure external Prometheus to scrape your application
3. Import Grafana dashboards into your external Grafana instance

## Configuration Options

### Option 1: Use External Monitoring Compose File

Use `podman-compose.prod-external-monitoring.yml` instead of the default production compose:

```bash
./scripts/podman-run-prod.sh up
# Or specify the external monitoring compose file directly:
podman-compose -f podman-compose.prod-external-monitoring.yml up -d
```

This exposes:
- Django metrics: `http://your-server:8000/metrics`
- PostgreSQL metrics: `http://your-server:9187/metrics` 
- System metrics: `http://your-server:9100/metrics`

### Option 2: Host Directory Mapping for Configuration

If you want to share configuration files with external monitoring:

```yaml
# In your external monitoring setup
volumes:
  # Share alert rules with external Prometheus
  - /path/to/talent-hub/monitoring/django_rules.yml:/etc/prometheus/rules/talent-hub.yml:ro
  
  # Share dashboard with external Grafana
  - /path/to/talent-hub/monitoring/grafana/dashboards:/var/lib/grafana/dashboards/talent-hub:ro
```

## Environment Variables

Add to your `.env.prod`:

```bash
# Application-specific ports for multi-app environment
DJANGO_PORT=8001          # Unique port per application
POSTGRES_EXPORTER_PORT=9187
NODE_EXPORTER_PORT=9100

# External monitoring labels
MONITORING_ENVIRONMENT=production
MONITORING_APPLICATION=talent-hub
```

## External Prometheus Configuration

Your external Prometheus server should include:

```yaml
scrape_configs:
  - job_name: 'talent-hub-django'
    static_configs:
      - targets: ['server1:8001', 'server2:8002']  # Multiple app instances
    metrics_path: '/metrics'
    labels:
      application: 'talent-hub'
      
  - job_name: 'talent-hub-postgres'
    static_configs:
      - targets: ['server1:9187']
    labels:
      application: 'talent-hub'
      service: 'database'
```

## Security Considerations

1. **Firewall Rules**: Ensure monitoring ports are only accessible from your monitoring infrastructure
2. **Authentication**: Consider adding basic auth to metrics endpoints for production
3. **Network Segmentation**: Use dedicated monitoring network if possible

## Multi-Application Setup

For monitoring multiple Django applications:

```bash
# Application 1 (talent-hub)
DJANGO_PORT=8001
POSTGRES_EXPORTER_PORT=9187
NODE_EXPORTER_PORT=9100

# Application 2 (other-app)  
DJANGO_PORT=8002
POSTGRES_EXPORTER_PORT=9188
NODE_EXPORTER_PORT=9101
```

## Grafana Dashboard Import

The dashboard at `monitoring/grafana/dashboards/django-dashboard.json` can be imported into your external Grafana instance via:
1. Grafana UI: Import Dashboard → Upload JSON file
2. File mounting: Mount dashboard directory to external Grafana
3. API: Use Grafana provisioning API to import programmatically

## Testing External Monitoring

```bash
# Check if metrics are exposed
curl http://your-server:8001/metrics
curl http://your-server:9187/metrics  # PostgreSQL
curl http://your-server:9100/metrics  # System metrics
```