pipeline {
    agent {
        label 'deployx-agent'
    }

    options {
        timestamps()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm

                sh '''
                    echo "=== Source Code ==="
                    ls -la app/
                    test -f app/Dockerfile
                    test -f app/requirements.txt
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                container('kaniko') {
                    sh '''
                        set -eu

                        echo "=== Building DeployX Flask Image ==="

                        /kaniko/executor \
                          --context "dir://${WORKSPACE}/app" \
                          --dockerfile "${WORKSPACE}/app/Dockerfile" \
                          --destination "deployx-flask:${BUILD_NUMBER}" \
                          --no-push \
                          --tarPath "${WORKSPACE}/deployx-flask.tar"

                        echo "=== Build Completed ==="
                    '''
                }
            }
        }

        stage('Trivy Security Scan') {
            steps {
                container('trivy') {
                    sh '''
                        set -eu

                        echo "=== Trivy Vulnerability Scan ==="

                        trivy image \
                          --input "${WORKSPACE}/deployx-flask.tar" \
                          --scanners vuln \
                          --severity HIGH,CRITICAL \
                          --exit-code 1

                        echo "=== Security Scan Passed ==="
                    '''
                }
            }
        }

        stage('Verify Build Artifact') {
            steps {
                sh '''
                    set -eu
                    test -s "${WORKSPACE}/deployx-flask.tar"
                    ls -lh "${WORKSPACE}/deployx-flask.tar"
                    echo "Image artifact verified successfully."
                '''
            }
        }
    }
}
