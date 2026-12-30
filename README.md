# DevOps software factory

![ci](https://github.com/meliuos/devops-tp4/actions/workflows/ci.yml/badge.svg)

Takes a small Flask service from a commit to a running Kubernetes deployment, with tests, security scans and
monitoring on the way. It started as coursework at INSAT (May 2026) with Jenkins. The GitHub Actions workflow was
added later so that anyone can see it run without setting up a Jenkins server.

## What runs

| Step | GitHub Actions (`.github/workflows/ci.yml`) | Jenkins (`Jenkinsfile`) |
| --- | --- | --- |
| Tests | pytest | pytest with coverage, SonarQube quality gate |
| Image scan | Trivy, fails on fixable HIGH or CRITICAL | Trivy, fails on HIGH or CRITICAL |
| Terraform scan | Trivy, fails on HIGH or CRITICAL | none |
| Cluster | kind, created and thrown away on each run | existing cluster, through a kubeconfig credential |
| Deploy | Terraform, then a second plan that must show no changes | Terraform, then Ansible |
| Check | HTTP smoke test on `/health` and `/metrics` | HTTP smoke test on `/health` |

The workflow needs no cloud account and no secrets. Actions are pinned by commit and the Trivy image by digest.

## Layout

- `terraform/`: namespace, config, deployment, service and ingress. Two replicas, rolling updates, probes, resource
  limits, non-root user, all Linux capabilities dropped.
- `ansible/`: the application deployment used by Jenkins, and the monitoring stack (kube-prometheus-stack Helm chart).
- `monitoring/`: Prometheus alert rules and a Grafana dashboard.
- `rapport/`: the original coursework report, in French.

## Run it locally

You need Docker, kind, kubectl and Terraform.

```bash
kind create cluster
docker build -t devops-tp4-app:local .
kind load docker-image devops-tp4-app:local
cd terraform
terraform init
terraform apply -var kube_context=kind-kind -var app_image=devops-tp4-app:local -var image_pull_policy=IfNotPresent
```

For the monitoring stack, choose a Grafana password first. The playbook stops if it is missing.

```bash
export GRAFANA_ADMIN_PASSWORD='...'
ansible-playbook -i ansible/inventory/hosts.yml ansible/playbooks/monitoring.yml
```

## Known limits

- In the Jenkins pipeline, Terraform and Ansible both manage the same Deployment, because the exercise asked for both.
  In a real setup one tool should own it. The GitHub Actions workflow uses Terraform only.
- Jenkins keeps the Terraform state in a file on its own disk, without locking. A shared setup needs a remote backend.
- The ingress needs an NGINX ingress controller, which the workflow does not install. The smoke test uses the NodePort.
