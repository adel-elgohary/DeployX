pipeline {
    agent {
        kubernetes {
            yaml '''
apiVersion: v1
kind: Pod
spec:
  serviceAccountName: jenkins
  automountServiceAccountToken: true
  containers:
    - name: awscli
      image: amazon/aws-cli:latest
      command: ["cat"]
      tty: true
      env:
        - name: AWS_REGION
          value: us-east-1
        - name: AWS_DEFAULT_REGION
          value: us-east-1
      volumeMounts:
        - name: docker-config
          mountPath: /docker-config
    - name: kaniko
      image: gcr.io/kaniko-project/executor:v1.23.2-debug
      command: ["cat"]
      tty: true
      volumeMounts:
        - name: docker-config
          mountPath: /kaniko/.docker
    - name: crane
      image: gcr.io/go-containerregistry/crane:debug
      command: ["cat"]
      tty: true
      env:
        - name: DOCKER_CONFIG
          value: /root/.docker
      volumeMounts:
        - name: docker-config
          mountPath: /root/.docker
    - name: trivy
      image: aquasec/trivy:0.69.3
      command: ["cat"]
      tty: true
    - name: sonar
      image: sonarsource/sonar-scanner-cli:5.0.1
      command: ["cat"]
      tty: true
      env:
        - name: SONAR_TOKEN
          valueFrom:
            secretKeyRef:
              name: sonarqube-token
              key: token
    - name: kubectl
      image: alpine/kubectl:1.36.4
      command: ["cat"]
      tty: true
      env:
        - name: AWS_REGION
          value: us-east-1
    - name: python
      image: python:3.12-slim
      command: ["cat"]
      tty: true
      env:
        - name: PIP_DISABLE_PIP_VERSION_CHECK
          value: "1"
  volumes:
    - name: docker-config
      emptyDir: {}
'''
        }
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        AWS_REGION     = 'us-east-1'
        ECR_REGISTRY   = '610699583602.dkr.ecr.us-east-1.amazonaws.com'
        ECR_REPOSITORY = 'devops27/reddit-clone'
        IMAGE_REPO     = '610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/reddit-clone'
        IMAGE_TAG      = "build-${env.BUILD_NUMBER}"
        NAMESPACE      = 'deployx'
        DEPLOYMENT     = 'readit'
        CONTAINER      = 'django'
        SONAR_HOST_URL = 'http://10.0.101.13:9000'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh '''
                    set -eu
                    echo "=== Source Code ==="
                    ls -la app/
                    test -f app/Dockerfile
                    test -f app/requirements.txt
                    test -f app/manage.py
                    test -f app/config/wsgi.py
                '''
            }
        }

        stage('Unit Tests') {
            steps {
                container('python') {
                    sh '''
                        set -eu
                        echo "=== Django unit tests ==="
                        pip install --no-cache-dir -r app/requirements.txt
                        cd app
                        python manage.py test --verbosity 2
                    '''
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                container('sonar') {
                    sh '''
                        set -eu
                        echo "=== SonarQube analysis ==="
                        cd app
                        sonar-scanner \
                          -Dsonar.host.url="${SONAR_HOST_URL}" \
                          -Dsonar.token="${SONAR_TOKEN}"
                        echo "=== SonarQube analysis submitted ==="
                    '''
                }
            }
        }

        stage('ECR Authentication') {
            steps {
                container('awscli') {
                    sh '''
                        set -eu
                        set +x
                        umask 077
                        echo "=== ECR authentication (IRSA) ==="
                        aws sts get-caller-identity
                        TOKEN="$(aws ecr get-login-password --region "${AWS_REGION}")"
                        AUTH="$(printf 'AWS:%s' "${TOKEN}" | base64 | tr -d '\\n')"
                        mkdir -p /docker-config
                        printf '{"auths":{"%s":{"auth":"%s"}}}' "${ECR_REGISTRY}" "${AUTH}" > /docker-config/config.json
                        chmod 600 /docker-config/config.json
                        unset TOKEN AUTH
                        echo "Docker config written for ${ECR_REGISTRY}"
                    '''
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                container('kaniko') {
                    sh '''
                        set -eu
                        echo "=== Building Readit (Django) image ==="
                        /kaniko/executor \
                          --context "dir://${WORKSPACE}/app" \
                          --dockerfile "${WORKSPACE}/app/Dockerfile" \
                          --destination "${IMAGE_REPO}:${IMAGE_TAG}" \
                          --no-push \
                          --tarPath "${WORKSPACE}/readit.tar"
                        echo "=== Build completed ==="
                    '''
                }
            }
        }

        stage('Trivy Security Scan') {
            steps {
                container('trivy') {
                    sh '''
                        set -eu
                        echo "=== Trivy vulnerability scan ==="
                        trivy image \
                          --input "${WORKSPACE}/readit.tar" \
                          --scanners vuln \
                          --severity HIGH,CRITICAL \
                          --exit-code 1
                        echo "=== Security scan passed ==="
                    '''
                }
            }
        }

        stage('Push to ECR') {
            steps {
                container('crane') {
                    sh '''
                        set -eu
                        echo "=== Pushing ${IMAGE_REPO}:${IMAGE_TAG} ==="
                        crane push "${WORKSPACE}/readit.tar" "${IMAGE_REPO}:${IMAGE_TAG}"
                        crane tag "${IMAGE_REPO}:${IMAGE_TAG}" latest
                        crane tag "${IMAGE_REPO}:${IMAGE_TAG}" stable
                        echo "=== Push completed ==="
                    '''
                }
            }
        }

        stage('Deploy to EKS') {
            // The Jenkins job is bound to refs/heads/main (see the job's branch
            // spec), so every build of this job is a main build. Using
            // `when { branch 'main' }` here would skip the stage because a
            // plain Pipeline-from-SCM job does not set BRANCH_NAME.
            steps {
                container('kubectl') {
                    sh '''
                        set -eu
                        echo "=== Deploying ${IMAGE_REPO}:${IMAGE_TAG} to ${NAMESPACE}/${DEPLOYMENT} ==="
                        kubectl -n "${NAMESPACE}" set image \
                          "deployment/${DEPLOYMENT}" \
                          "${CONTAINER}=${IMAGE_REPO}:${IMAGE_TAG}"
                        kubectl -n "${NAMESPACE}" rollout status \
                          "deployment/${DEPLOYMENT}" \
                          --timeout=180s
                        kubectl -n "${NAMESPACE}" get pods -l "app=${DEPLOYMENT}" -o wide
                    '''
                }
            }
        }

        stage('Health Verification') {
            steps {
                container('kubectl') {
                    sh '''
                        set -eu
                        echo "=== Smoke test: GET /healthz/ ==="
                        POD="$(kubectl -n "${NAMESPACE}" get pod -l "app=${DEPLOYMENT}" -o jsonpath='{.items[0].metadata.name}')"
                        kubectl -n "${NAMESPACE}" exec "${POD}" -c "${CONTAINER}" -- \
                          python -c "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/healthz/', timeout=5); print(r.read().decode()); raise SystemExit(0 if r.status == 200 else 1)"
                        echo
                        echo "=== Health check passed ==="
                    '''
                }
            }
        }
    }

    post {
        failure {
            container('kubectl') {
                sh '''
                    kubectl -n "${NAMESPACE}" get pods -l "app=${DEPLOYMENT}" -o wide || true
                    kubectl -n "${NAMESPACE}" describe "deployment/${DEPLOYMENT}" || true
                '''
            }
        }
    }
}
