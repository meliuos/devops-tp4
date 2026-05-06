pipeline {
    agent any

    environment {
        // ── Docker Hub ────────────────────────────────────────────────────────
        DOCKER_HUB_USER    = 'meliuos'          // ← change to your Docker Hub username
        DOCKER_IMAGE_NAME  = "${DOCKER_HUB_USER}/devops-tp4-app"
        DOCKER_IMAGE_TAG   = "${BUILD_NUMBER}"
        DOCKER_CREDENTIALS = 'f0547ed7-d62c-40e1-8aa5-7189a445a73a'   // Jenkins credential ID

        // ── SonarQube ─────────────────────────────────────────────────────────
        SONAR_HOST_URL     = 'http://sonarqube:9000'
        SONAR_PROJECT_KEY  = 'devops-tp4'

        // ── Kubernetes / Ansible ──────────────────────────────────────────────
        KUBECONFIG_CRED    = '1fb0bfc3-1f28-455b-8523-3e9f54e458e2'  // Jenkins credential ID
        K8S_NAMESPACE      = 'devops-tp4'
        APP_URL            = "http://localhost:30080"   // NodePort URL for smoke test

        // ── Terraform ─────────────────────────────────────────────────────────
        TF_WORKSPACE       = 'default'
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 45, unit: 'MINUTES')
        timestamps()
        ansiColor('xterm')
    }

    stages {

        // ══════════════════════════════════════════════════════════════════════
        // STAGE 0 — Checkout
        // ══════════════════════════════════════════════════════════════════════
        stage('Checkout') {
            steps {
                echo '=== [0] Checkout du code source ==='
                checkout scm
                sh 'git log --oneline -5'
            }
        }

        // ══════════════════════════════════════════════════════════════════════
        // EXERCISE 1 — CI & Code Quality
        // ══════════════════════════════════════════════════════════════════════
        stage('Install Dependencies') {
            steps {
                echo '=== [1] Installation des dépendances Python ==='
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r app/requirements.txt
                    pip install pytest pytest-cov coverage
                '''
            }
        }

        stage('Unit Tests') {
            steps {
                echo '=== [2] Exécution des tests unitaires ==='
                sh '''
                    . venv/bin/activate
                    pytest app/tests/ -v \
                        --tb=short \
                        --junitxml=test-results/junit.xml \
                        --cov=app \
                        --cov-report=xml:coverage.xml \
                        --cov-report=html:htmlcov \
                        --cov-report=term-missing
                '''
            }
            post {
                always {
                    junit 'test-results/junit.xml'
                    publishHTML(target: [
                        allowMissing: false,
                        alwaysLinkToLastBuild: true,
                        keepAll: true,
                        reportDir: 'htmlcov',
                        reportFiles: 'index.html',
                        reportName: 'Coverage Report'
                    ])
                }
            }
        }

        stage('Static Analysis - SonarQube') {
            steps {
                echo '=== [3] Analyse statique SonarQube ==='
                withSonarQubeEnv('SonarQube') {
                    sh '''
                        sonar-scanner \
                          -Dsonar.projectKey=${SONAR_PROJECT_KEY} \
                          -Dsonar.projectName="DevOps TP4" \
                          -Dsonar.sources=app \
                          -Dsonar.tests=app/tests \
                          -Dsonar.exclusions=app/tests/** \
                          -Dsonar.python.coverage.reportPaths=coverage.xml \
                          -Dsonar.python.version=3.12 \
                          -Dsonar.host.url=${SONAR_HOST_URL}
                    '''
                }
            }
        }

        stage('Quality Gate') {
            steps {
                echo '=== [4] Vérification du Quality Gate SonarQube ==='
                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        // ══════════════════════════════════════════════════════════════════════
        // EXERCISE 2 — Artifact & Security
        // ══════════════════════════════════════════════════════════════════════
        stage('Docker Build') {
            steps {
                echo '=== [5] Construction de l\'image Docker ==='
                sh """
                    docker build \
                        --build-arg BUILD_NUMBER=${BUILD_NUMBER} \
                        --label "build.number=${BUILD_NUMBER}" \
                        --label "git.commit=\$(git rev-parse --short HEAD)" \
                        -t ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG} \
                        -t ${DOCKER_IMAGE_NAME}:latest \
                        .
                """
                sh "docker images | grep ${DOCKER_IMAGE_NAME}"
            }
        }

        stage('Image Security Scan - Trivy') {
            steps {
                echo '=== [6] Scan de sécurité Trivy ==='
                sh """
                    trivy image \
                        --exit-code 0 \
                        --severity LOW,MEDIUM \
                        --format table \
                        ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}

                    trivy image \
                        --exit-code 1 \
                        --severity HIGH,CRITICAL \
                        --format json \
                        --output trivy-report-${BUILD_NUMBER}.json \
                        ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG} || {
                            echo 'CRITICAL/HIGH vulnerabilities found — check trivy-report-${BUILD_NUMBER}.json'
                            exit 1
                        }
                """
            }
            post {
                always {
                    archiveArtifacts artifacts: "trivy-report-*.json", allowEmptyArchive: true
                }
            }
        }

        stage('Docker Push') {
            steps {
                echo '=== [7] Publication de l\'image sur Docker Hub ==='
                withCredentials([usernamePassword(
                    credentialsId: "${DOCKER_CREDENTIALS}",
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}
                        docker push ${DOCKER_IMAGE_NAME}:latest
                        echo "Image publiée: ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}"
                    '''
                }
            }
        }

        // ══════════════════════════════════════════════════════════════════════
        // EXERCISE 3 — Infrastructure & Deployment
        // ══════════════════════════════════════════════════════════════════════
        stage('Terraform Init & Plan') {
            steps {
                echo '=== [8] Terraform — Provisionnement de l\'infrastructure ==='
                withCredentials([file(
                    credentialsId: "${KUBECONFIG_CRED}",
                    variable: 'KUBECONFIG_FILE'
                )]) {
                    dir('terraform') {
                        sh '''
                            rm -f /tmp/kubeconfig.yaml
                            cp $KUBECONFIG_FILE /tmp/kubeconfig.yaml

                            # Restore persisted state so Terraform remembers previously created resources
                            TF_STATE_DIR=/var/jenkins_home/terraform-state
                            mkdir -p $TF_STATE_DIR
                            if [ -f $TF_STATE_DIR/terraform.tfstate ]; then
                                cp $TF_STATE_DIR/terraform.tfstate terraform.tfstate
                                echo "State file restored from $TF_STATE_DIR"
                            fi

                            # Cache providers outside workspace so cleanWs() doesn't re-download them
                            export TF_PLUGIN_CACHE_DIR=/var/jenkins_home/terraform-plugin-cache
                            mkdir -p $TF_PLUGIN_CACHE_DIR

                            terraform init -input=false
                            terraform validate

                            # Import all resources that may exist in the cluster but not in state
                            TF_IMPORT_VARS="-var=kubeconfig_path=/tmp/kubeconfig.yaml -var=app_image=${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG} -var=namespace=${K8S_NAMESPACE} -input=false"

                            terraform import $TF_IMPORT_VARS kubernetes_namespace.app           ${K8S_NAMESPACE}                              2>/dev/null || true
                            terraform import $TF_IMPORT_VARS kubernetes_namespace.monitoring    monitoring                                    2>/dev/null || true
                            terraform import $TF_IMPORT_VARS kubernetes_config_map.app_config   ${K8S_NAMESPACE}/app-config                   2>/dev/null || true
                            terraform import $TF_IMPORT_VARS kubernetes_deployment.app          ${K8S_NAMESPACE}/devops-tp4-app               2>/dev/null || true
                            terraform import $TF_IMPORT_VARS kubernetes_service.app             ${K8S_NAMESPACE}/devops-tp4-app               2>/dev/null || true
                            terraform import $TF_IMPORT_VARS kubernetes_ingress_v1.app          ${K8S_NAMESPACE}/devops-tp4-ingress           2>/dev/null || true

                            terraform plan \
                                -var="kubeconfig_path=/tmp/kubeconfig.yaml" \
                                -var="app_image=${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}" \
                                -var="namespace=${K8S_NAMESPACE}" \
                                -out=tfplan \
                                -input=false
                        '''
                    }
                }
            }
            post {
                always {
                    archiveArtifacts artifacts: 'terraform/tfplan', allowEmptyArchive: true
                }
            }
        }

        stage('Terraform Apply') {
            steps {
                echo '=== [9] Terraform Apply — Création des ressources ==='
                withCredentials([file(
                    credentialsId: "${KUBECONFIG_CRED}",
                    variable: 'KUBECONFIG_FILE'
                )]) {
                    dir('terraform') {
                        sh '''
                            rm -f /tmp/kubeconfig.yaml
                            cp $KUBECONFIG_FILE /tmp/kubeconfig.yaml
                            terraform apply -input=false -auto-approve tfplan

                            # Persist state outside workspace so cleanWs() doesn't lose it
                            TF_STATE_DIR=/var/jenkins_home/terraform-state
                            mkdir -p $TF_STATE_DIR
                            cp terraform.tfstate $TF_STATE_DIR/terraform.tfstate
                            echo "State file saved to $TF_STATE_DIR"

                            terraform output -json > /tmp/terraform-outputs.json
                            cp /tmp/terraform-outputs.json ../terraform-outputs.json || true
                        '''
                    }
                }
                archiveArtifacts artifacts: 'terraform-outputs.json', allowEmptyArchive: true
            }
        }

        stage('Ansible Deploy') {
            steps {
                echo '=== [10] Ansible — Configuration et déploiement Kubernetes ==='
                withCredentials([file(
                    credentialsId: "${KUBECONFIG_CRED}",
                    variable: 'KUBECONFIG_FILE'
                )]) {
                    sh """
                        cp \$KUBECONFIG_FILE \$WORKSPACE/kubeconfig.yaml
                        export KUBECONFIG=\$WORKSPACE/kubeconfig.yaml

                        ansible-playbook \
                            -i ansible/inventory/hosts.yml \
                            ansible/playbooks/deploy.yml \
                            -e "app_image=${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}" \
                            -e "app_version=${BUILD_NUMBER}" \
                            -e "namespace=${K8S_NAMESPACE}" \
                            -e "kubeconfig=\$WORKSPACE/kubeconfig.yaml" \
                            -v
                    """
                }
            }
        }

        stage('Smoke Test') {
            steps {
                echo '=== [11] Smoke Test — Vérification de l\'accessibilité ==='
                withCredentials([file(
                    credentialsId: "${KUBECONFIG_CRED}",
                    variable: 'KUBECONFIG_FILE'
                )]) {
                    sh """
                        # Resolve the Kubernetes node IP — works whether Jenkins runs in Docker or on the host
                        NODE_IP=\$(kubectl --kubeconfig=\$KUBECONFIG_FILE get nodes \
                            -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
                        APP_URL="http://\${NODE_IP}:30080"
                        echo "Testing against \$APP_URL"

                        echo 'Attente du démarrage des pods (60s max)...'
                        for i in \$(seq 1 12); do
                            STATUS=\$(curl -s -o /dev/null -w '%{http_code}' \$APP_URL/health)
                            echo "Tentative \$i/12 — HTTP Status: \$STATUS"
                            if [ "\$STATUS" = "200" ]; then
                                echo "Application accessible! Smoke test réussi."
                                exit 0
                            fi
                            sleep 5
                        done
                        echo "ÉCHEC: L'application n'est pas accessible après 60 secondes."
                        exit 1
                    """
                }
            }
        }

    }

    // ══════════════════════════════════════════════════════════════════════════
    // POST ACTIONS
    // ══════════════════════════════════════════════════════════════════════════
    post {
        always {
            echo '=== Nettoyage post-pipeline ==='
            sh '''
                docker rmi ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG} || true
                docker rmi ${DOCKER_IMAGE_NAME}:latest || true
                docker logout || true
                rm -f kubeconfig.yaml
            '''
            cleanWs()
        }
        success {
            echo """
            ╔══════════════════════════════════════════════════════╗
            ║   PIPELINE RÉUSSI — Build #${BUILD_NUMBER}           ║
            ║   Image: ${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}    ║
            ║   App  : ${APP_URL}                                   ║
            ╚══════════════════════════════════════════════════════╝
            """
        }
        failure {
            echo "PIPELINE ÉCHOUÉ — Build #${BUILD_NUMBER}"
        }
    }
}
