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

    - name: kubectl
      image: alpine/kubectl:1.36.4
      command: ["cat"]
      tty: true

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
        AWS_REGION = 'us-east-1'
        ECR_REGISTRY = '610699583602.dkr.ecr.us-east-1.amazonaws.com'
        ECR_REPOSITORY = 'devops27/flask-task-manager'
        IMAGE_REPO = '610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/flask-task-manager'
        IMAGE_TAG = "build-${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh '''
                    set -eu
                    test -f app/Dockerfile
                    test -f app/requirements.txt
                    test -f app/app.py
                    echo "Source code verified."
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

                        echo "=== IRSA Identity ==="
                        aws sts get-caller-identity

                        PASSWORD="$(aws ecr get-login-password --region "${AWS_REGION}")"
                        AUTH="$(printf 'AWS:%s' "$PASSWORD" | base64 | tr -d '\\n')"

                        printf '{"auths":{"%s":{"auth":"%s"}}}\\n' \
                          "${ECR_REGISTRY}" "$AUTH" > /docker-config/config.json

                        chmod 600 /docker-config/config.json
                        unset PASSWORD AUTH

                        echo "ECR authentication configured."
                    '''
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                container('kaniko') {
                    sh '''
                        set -eu

                        /kaniko/executor \
                          --context "dir://${WORKSPACE}/app" \
                          --dockerfile "${WORKSPACE}/app/Dockerfile" \
                          --destination "${IMAGE_REPO}:${IMAGE_TAG}" \
                          --no-push \
                          --tarPath "${WORKSPACE}/deployx-flask.tar"

                        test -s "${WORKSPACE}/deployx-flask.tar"
                        echo "Image build completed."
                    '''
                }
            }
        }

        stage('Trivy Security Scan') {
            steps {
                container('trivy') {
                    sh '''
                        set -eu

                        trivy image \
                          --input "${WORKSPACE}/deployx-flask.tar" \
                          --scanners vuln \
                          --severity HIGH,CRITICAL \
                          --exit-code 1

                        echo "Trivy scan passed."
                    '''
                }
            }
        }

        stage('Push Image to ECR') {
            steps {
                container('crane') {
                    sh '''
                        set -eu

                        test -s /root/.docker/config.json

                        crane push \
                          "${WORKSPACE}/deployx-flask.tar" \
                          "${IMAGE_REPO}:${IMAGE_TAG}"

                        crane tag "${IMAGE_REPO}:${IMAGE_TAG}" latest

                        echo "Image pushed successfully."
                    '''
                }
            }
        }

        stage('Verify ECR Image') {
            steps {
                container('awscli') {
                    sh '''
                        set -eu

                        aws ecr describe-images \
                          --repository-name "${ECR_REPOSITORY}" \
                          --image-ids imageTag="${IMAGE_TAG}" \
                          --region "${AWS_REGION}" \
                          --query 'imageDetails[0].{Tags:imageTags,Digest:imageDigest}' \
                          --output json

                        echo "ECR image verified."
                    '''
                }
            }
        }

        stage('Deploy to EKS') {
            steps {
                container('kubectl') {
                    sh '''
                        set -eu

                        echo "=== Deploying ${IMAGE_TAG} to EKS ==="

                        kubectl version --client

                        PATCH="$(printf '{"spec":{"template":{"spec":{"containers":[{"name":"flask","image":"%s:%s","env":[{"name":"APPLICATION_BASE_PATH","value":"/app"}]}]}}}}' \
                          "$IMAGE_REPO" "$IMAGE_TAG")"

                        kubectl patch deployment deployx-flask \
                          -n deployx \
                          --type=strategic \
                          -p "$PATCH"

                        kubectl rollout status deployment/deployx-flask \
                          -n deployx --timeout=180s

                        DEPLOYED_IMAGE="$(kubectl get deployment deployx-flask \
                          -n deployx \
                          -o jsonpath='{.spec.template.spec.containers[?(@.name=="flask")].image}')"

                        DEPLOYED_BASE_PATH="$(kubectl get deployment deployx-flask \
                          -n deployx \
                          -o jsonpath='{.spec.template.spec.containers[?(@.name=="flask")].env[?(@.name=="APPLICATION_BASE_PATH")].value}')"

                        test "$DEPLOYED_IMAGE" = "${IMAGE_REPO}:${IMAGE_TAG}"
                        test "$DEPLOYED_BASE_PATH" = "/app"

                        kubectl get deployment deployx-flask -n deployx

                        echo "Deployment verified: ${DEPLOYED_IMAGE}"
                        echo "Application base path verified: ${DEPLOYED_BASE_PATH}"
                    '''
                }
            }
        }
    }
}
