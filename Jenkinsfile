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
    - name: kubectl
      image: bitnami/kubectl:latest
      command: ["cat"]
      tty: true
      env:
        - name: AWS_REGION
          value: us-east-1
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
        ECR_REPOSITORY = 'devops27/flask-task-manager'
        IMAGE_REPO     = '610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/flask-task-manager'
        IMAGE_TAG      = "build-${env.BUILD_NUMBER}"
        NAMESPACE      = 'deployx'
        DEPLOYMENT     = 'deployx-flask'
        CONTAINER      = 'flask'
    }

    environment {
        AWS_REGION = 'us-east-1'
        ECR_REGISTRY = '610699583602.dkr.ecr.us-east-1.amazonaws.com'
        ECR_REPOSITORY = 'devops27/flask-task-manager'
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
                    test -f app/app.py
                '''
            }
        }

        stage('ECR Authentication') {
            steps {
                container('awscli') {
                    sh '''
                        set -eu
                        echo "=== ECR authentication (IRSA) ==="
                        aws sts get-caller-identity
                        TOKEN="$(aws ecr get-login-password --region "${AWS_REGION}")"
                        AUTH="$(printf 'AWS:%s' "${TOKEN}" | base64 | tr -d '\\n')"
                        mkdir -p /docker-config
                        printf '{"auths":{"%s":{"auth":"%s"}}}' "${ECR_REGISTRY}" "${AUTH}" > /docker-config/config.json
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
                        echo "=== Building DeployX Flask image ==="
                        /kaniko/executor \
                          --context "dir://${WORKSPACE}/app" \
                          --dockerfile "${WORKSPACE}/app/Dockerfile" \
                          --destination "${IMAGE_REPO}:${IMAGE_TAG}" \
                          --no-push \
                          --tarPath "${WORKSPACE}/deployx-flask.tar"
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
                          --input "${WORKSPACE}/deployx-flask.tar" \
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
                        crane push "${WORKSPACE}/deployx-flask.tar" "${IMAGE_REPO}:${IMAGE_TAG}"
                        crane tag "${IMAGE_REPO}:${IMAGE_TAG}" latest
                        echo "=== Push completed ==="
                    '''
                }
            }
        }

        stage('Deploy to EKS') {
            when {
                anyOf {
                    branch 'main'
                    branch 'feature/jenkins-flask-cicd'
                }
            }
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
            when {
                anyOf {
                    branch 'main'
                    branch 'feature/jenkins-flask-cicd'
                }
            }
            steps {
                container('kubectl') {
                    sh '''
                        set -eu
                        echo "=== Smoke test: GET /health ==="
                        POD="$(kubectl -n "${NAMESPACE}" get pod -l "app=${DEPLOYMENT}" -o jsonpath='{.items[0].metadata.name}')"
                        kubectl -n "${NAMESPACE}" exec "${POD}" -c "${CONTAINER}" -- \
                          wget -qO- http://127.0.0.1:8000/health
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

        stage('ECR Authentication') {
            steps {
                container('awscli') {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        echo "=== Authenticating with Amazon ECR ==="

                        PASSWORD="$(aws ecr get-login-password \
                          --region "${AWS_REGION}")"

                        AUTH="$(printf 'AWS:%s' "$PASSWORD" \
                          | base64 | tr -d '\\n')"

                        mkdir -p /docker-config

                        printf '{"auths":{"%s":{"auth":"%s"}}}\\n' \
                          "${ECR_REGISTRY}" "$AUTH" \
                          > /docker-config/config.json

                        chmod 600 /docker-config/config.json

                        unset PASSWORD AUTH

                        echo "ECR authentication configured successfully."
                    '''
                }
            }
        }

        stage('Push Image to ECR') {
            steps {
                container('crane') {
                    sh '''
                        set -eu

                        IMAGE_URI="${ECR_REGISTRY}/${ECR_REPOSITORY}:${BUILD_NUMBER}"

                        echo "=== Pushing Image to ECR ==="
                        echo "Image: ${IMAGE_URI}"

                        test -s /root/.docker/config.json
                        test -s "${WORKSPACE}/deployx-flask.tar"

                        crane push \
                          "${WORKSPACE}/deployx-flask.tar" \
                          "${IMAGE_URI}"

                        echo "=== ECR Push Completed ==="
                    '''
                }
            }
        }

        stage('Verify ECR Image') {
            steps {
                container('awscli') {
                    sh '''
                        set -eu

                        echo "=== Verifying Image in ECR ==="

                        aws ecr describe-images \
                          --repository-name "${ECR_REPOSITORY}" \
                          --image-ids imageTag="${BUILD_NUMBER}" \
                          --region "${AWS_REGION}" \
                          --query 'imageDetails[0].{Tags:imageTags,Digest:imageDigest}' \
                          --output json

                        echo "ECR image verification completed."
                    '''
                }
            }
        }
    }
}
