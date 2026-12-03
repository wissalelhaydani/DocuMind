pipeline {
    agent any
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 45, unit: 'MINUTES')
        timestamps()
    }
    parameters {
        string(name: 'DOCKERHUB_USERNAME', defaultValue: 'wissalhid', description: 'Docker Hub namespace')
        string(name: 'DOCKER_IMAGE', defaultValue: 'documind-ai', description: 'Docker Hub repository name')
        string(name: 'CONTAINER_NAME', defaultValue: 'documind-ai')
        string(name: 'APP_PORT', defaultValue: '8092')
        string(name: 'DOCKERHUB_CREDENTIALS_ID', defaultValue: 'dockerhub-credentials')
        string(name: 'PYTHON_EXE', defaultValue: '', description: 'Optional absolute path to Python 3.12 on this node')
        string(name: 'PYTHON_WHEEL_DIR', defaultValue: '', description: 'Optional trusted Windows wheel cache on the agent')
        string(name: 'DOCKER_WHEEL_DIR', defaultValue: '', description: 'Optional trusted Linux wheel cache on the agent')
        string(name: 'DOCKER_EXE', defaultValue: '', description: 'Optional path to the Docker Desktop CLI on this node')
        string(name: 'DEPLOY_ENV_FILE', defaultValue: '', description: 'Optional protected file on the agent')
    }
    environment { APP_VERSION = '0.1.0' }
    stages {
        stage('Checkout') {
            steps {
                script {
                    if (isUnix()) { error('DocuMind requires a Windows agent for this pipeline.') }
                    def scmInfo = checkout scm
                    env.GIT_COMMIT = scmInfo.GIT_COMMIT
                    if (!(params.DOCKERHUB_USERNAME ==~ /[a-z0-9_-]+/) ||
                        !(params.DOCKER_IMAGE ==~ /[a-z0-9._-]+/)) {
                        error('Configure a valid Docker Hub namespace and repository.')
                    }
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${env.GIT_COMMIT.take(12)}"
                    env.IMAGE_REF = "${params.DOCKERHUB_USERNAME}/${params.DOCKER_IMAGE}:${env.IMAGE_TAG}"
                    env.CI_DOCKER_CONFIG = "${pwd(tmp: true)}/documind-docker-${env.BUILD_NUMBER}"
                    env.DOCKER_HOST = 'npipe:////./pipe/dockerDesktopLinuxEngine'
                }
            }
        }
        stage('Install Dependencies') {
            steps {
                powershell '''
                    if ($env:PYTHON_EXE) {
                        & $env:PYTHON_EXE -m venv .venv
                    } else {
                        py -3.12 -m venv .venv
                    }
                    if ($LASTEXITCODE) { exit $LASTEXITCODE }
                    & .venv/Scripts/python.exe -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))"
                    if ($LASTEXITCODE) { throw 'The test environment must use Python 3.12.' }
                    $wheelArgs = @()
                    if ($env:PYTHON_WHEEL_DIR) { $wheelArgs = @('--no-index', '--find-links', $env:PYTHON_WHEEL_DIR) }
                    & .venv/Scripts/python.exe -m pip install @wheelArgs -r requirements-dev.txt
                    exit $LASTEXITCODE
                '''
            }
        }
        stage('Unit Tests') {
            steps {
                powershell '''
                    $reports = "reports/$env:BUILD_NUMBER"
                    New-Item -ItemType Directory -Force -Path $reports | Out-Null
                    & .venv/Scripts/python.exe -m pytest -m "not real_rag" "--junitxml=$reports/junit.xml" --cov=app --cov-report=term-missing "--cov-report=xml:$reports/coverage.xml"
                    exit $LASTEXITCODE
                '''
            }
        }
        stage('Docker Build') {
            steps {
                script {
                    def dockerDir = powershell(returnStdout: true, script: '''
                        $ErrorActionPreference = 'Stop'
                        $cli = $env:DOCKER_EXE
                        if (-not $cli) { $cli = (Get-Command docker -ErrorAction SilentlyContinue).Source }
                        if (-not $cli -and $env:PYTHON_EXE -match '^[A-Za-z]:[\\\\]Users[\\\\][^\\\\]+') {
                            $cli = Join-Path $Matches[0] 'AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe'
                        }
                        if (-not $cli -or -not (Test-Path -LiteralPath $cli -PathType Leaf)) {
                            throw 'Docker CLI not found under the Jenkins account. Set DOCKER_EXE to the installed CLI.'
                        }
                        Split-Path -LiteralPath $cli
                    ''').trim()
                    env.PATH = "${dockerDir};${env.PATH}"
                    env.DOCUMIND_DOCKER_BIN = dockerDir
                }
                powershell '''
                    $ErrorActionPreference = 'Stop'
                    $env:DOCKER_CONFIG = $env:CI_DOCKER_CONFIG
                    New-Item -ItemType Directory -Force -Path $env:DOCKER_CONFIG | Out-Null
                    $plugins = Join-Path (Split-Path -LiteralPath $env:DOCUMIND_DOCKER_BIN) 'cli-plugins'
                    $dockerSettings = @{ cliPluginsExtraDirs = @($plugins) } | ConvertTo-Json
                    [IO.File]::WriteAllText((Join-Path $env:DOCKER_CONFIG 'config.json'), $dockerSettings)
                    if ($env:DOCKER_WHEEL_DIR) {
                        Get-ChildItem -LiteralPath $env:DOCKER_WHEEL_DIR -Filter '*.whl' -File |
                            Copy-Item -Destination docker/wheelhouse/
                    }
                    docker build --tag $env:IMAGE_REF --build-arg "APP_VERSION=$env:APP_VERSION" --build-arg "APP_BUILD=$env:BUILD_NUMBER" --build-arg "APP_COMMIT=$env:GIT_COMMIT" .
                    exit $LASTEXITCODE
                '''
                script {
                    env.LOCAL_IMAGE_ID = powershell(returnStdout: true, script: '''
                        $env:DOCKER_CONFIG = $env:CI_DOCKER_CONFIG
                        docker image inspect --format '{{.Id}}' $env:IMAGE_REF
                        exit $LASTEXITCODE
                    ''').trim()
                }
            }
        }
        stage('Docker Push') {
            steps {
                withCredentials([usernamePassword(credentialsId: params.DOCKERHUB_CREDENTIALS_ID,
                    usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_TOKEN')]) {
                    powershell '''
                        $env:DOCKER_CONFIG = $env:CI_DOCKER_CONFIG
                        New-Item -ItemType Directory -Force -Path $env:DOCKER_CONFIG | Out-Null
                        if (-not $env:REGISTRY_TOKEN -or -not $env:REGISTRY_USER) {
                            throw 'The Docker Hub credential must contain a username and an access token.'
                        }
                        $registryUser = $env:REGISTRY_USER.Trim()
                        $env:REGISTRY_TOKEN.Trim() | docker login --username $registryUser --password-stdin
                        if ($LASTEXITCODE) { exit $LASTEXITCODE }
                        docker push $env:IMAGE_REF
                        exit $LASTEXITCODE
                    '''
                }
            }
        }
        stage('Docker Pull') {
            steps {
                powershell '''
                    $env:DOCKER_CONFIG = $env:CI_DOCKER_CONFIG
                    docker pull $env:IMAGE_REF
                    if ($LASTEXITCODE) { exit $LASTEXITCODE }
                    $pulled = docker image inspect --format '{{.Id}}' $env:IMAGE_REF
                    if ($LASTEXITCODE -or $pulled -ne $env:LOCAL_IMAGE_ID) { throw "Published image identity mismatch." }
                '''
            }
        }
        stage('Deploy') {
            steps {
                powershell '''
                    $ErrorActionPreference = 'Stop'
                    $deployArgs = @{ Image = $env:LOCAL_IMAGE_ID; Name = $env:CONTAINER_NAME; Port = $env:APP_PORT }
                    if ($env:DEPLOY_ENV_FILE) { $deployArgs.EnvFile = $env:DEPLOY_ENV_FILE }
                    & ./scripts/deploy.ps1 @deployArgs
                '''
            }
        }
        stage('Health Check') {
            steps {
                powershell '''
                    $reports = "reports/$env:BUILD_NUMBER"
                    & .venv/Scripts/python.exe scripts/smoke_test.py --url "http://127.0.0.1:$env:APP_PORT" --version $env:APP_VERSION --build $env:BUILD_NUMBER --commit $env:GIT_COMMIT |
                        Tee-Object -FilePath "$reports/smoke.json"
                    if ($LASTEXITCODE) { exit $LASTEXITCODE }
                    docker exec $env:CONTAINER_NAME python -m app.rag_probe | Tee-Object -FilePath "$reports/rag-probe.txt"
                    exit $LASTEXITCODE
                '''
            }
        }
    }
    post {
        always {
            junit testResults: "reports/${env.BUILD_NUMBER}/junit.xml", allowEmptyResults: true
            archiveArtifacts artifacts: "reports/${env.BUILD_NUMBER}/*", allowEmptyArchive: true
            powershell '''
                $configDir = $env:CI_DOCKER_CONFIG
                if ($configDir -and (Test-Path -LiteralPath $configDir)) {
                    $configItem = Get-Item -LiteralPath $configDir
                    $expectedDir = Join-Path "$($env:WORKSPACE)@tmp" "documind-docker-$env:BUILD_NUMBER"
                    if ($configItem.FullName -ne [IO.Path]::GetFullPath($expectedDir) -or
                        ($configItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                        throw 'Refusing to clean an unexpected Docker configuration directory.'
                    }
                    Remove-Item -LiteralPath $configItem.FullName -Recurse -Force -ErrorAction Stop
                }
                Write-Output "Image: $env:IMAGE_REF"
                Write-Output "URL: http://127.0.0.1:$env:APP_PORT"
            '''
            echo "Build result: ${currentBuild.currentResult}"
        }
    }
}
