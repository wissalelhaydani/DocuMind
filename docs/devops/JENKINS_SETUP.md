# Jenkins sur Windows

1. Ouvrir Docker Desktop et sélectionner les conteneurs Linux.
2. Dans PowerShell, exécuter `java -version`, `git --version`, `py -3.12 --version` et `docker info`. Vérifier également le port avec `Get-NetTCPConnection -LocalPort 8092 -State Listen`.
3. Pour Jenkins installé en service, ouvrir `services.msc`, repérer Jenkins, vérifier le compte dans l'onglet **Connexion** et démarrer le service. Pour une installation WAR existante, lancer `java -jar jenkins.war --httpPort=8080` via son compte dédié. Visiter `http://127.0.0.1:8080`.
4. Installer les plugins Pipeline, Pipeline: Declarative, Pipeline: Nodes and Processes, Git, Credentials Binding, JUnit, Timestamper et Pipeline Stage View via **Manage Jenkins → Plugins**.
5. Sur ce Jenkins local, utiliser le nœud Windows déjà disponible. Depuis ce nœud, exécuter les quatre commandes de l'étape 2 sous le compte qui lance les builds. Un pipeline temporaire avec `powershell 'whoami; docker info; exit $LASTEXITCODE'` permet de vérifier le compte et l'accès au moteur.
   Pour un interpréteur Python 3.12 isolé installé sans le lanceur Windows, renseigner son chemin absolu dans le paramètre `PYTHON_EXE` et vérifier qu'il est lisible par le compte Jenkins.
6. Si le pipe Docker refuse l'accès, vérifier que Docker Desktop tourne et identifier le compte réel du nœud. Utiliser de préférence un agent Windows lancé sous le compte local déjà autorisé à utiliser Docker Desktop. Si les paramètres Docker de l'organisation exigent un groupe dédié, faire configurer les droits du compte par l'administrateur de la machine. Éviter d'exposer le daemon Docker par TCP sans authentification.
   Si Jenkins ne trouve pas la commande `docker`, renseigner `DOCKER_EXE` avec le chemin de `docker.exe` retourné par `(Get-Command docker).Source` dans la session Windows où Docker Desktop fonctionne. Le pipeline utilise le chemin pour ce job.
7. Après autorisation, créer le dépôt GitHub, ajouter son URL comme distant et pousser la branche à construire. Pour un dépôt privé, ajouter des credentials adaptés au protocole Git dans Jenkins sous `github-credentials`.
8. Créer le dépôt et les credentials Docker Hub selon [le guide du registre](DOCKER_HUB_SETUP.md).
9. Choisir **New Item → Pipeline**, puis **Pipeline script from SCM → Git**. Saisir l'URL GitHub, choisir les credentials si nécessaires, sélectionner la branche et saisir `Jenkinsfile` dans **Script Path**.
10. Lancer **Build with Parameters** lorsque les paramètres sont disponibles. Renseigner l'espace de noms et le dépôt Docker Hub, garder le port `8092` si disponible, et sélectionner l'identifiant approprié. Pour Ollama, renseigner `DEPLOY_ENV_FILE` avec le chemin d'un fichier protégé sur l'agent. Il peut contenir `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://host.docker.internal:11434` et `OLLAMA_MODEL=qwen2.5:1.5b`.
    Pour un réseau lent, `PYTHON_WHEEL_DIR` peut désigner un cache complet de roues Windows, et `DOCKER_WHEEL_DIR` un cache de roues Linux. Les chemins sont des paramètres du job et restent propres à l'agent.
11. Ouvrir **Stage View** et vérifier les huit étapes. Dans **Console Output**, comparer le tag image, l'identifiant de build et le commit. Ouvrir les rapports JUnit et les artefacts de couverture et de smoke test.
12. Depuis l'agent, ouvrir [l'application](http://127.0.0.1:8092) et vérifier `docker ps --filter name=documind-ai`. Ajouter un premier compte avec `docker exec -it documind-ai flask --app wsgi add-user admin@example.test`.

Sur un agent Linux, utiliser `sh`, `python3.12 -m venv .venv` et `.venv/bin/python`. Remplacer le script PowerShell de déploiement par un script local contrôlant le conteneur et le port, puis conserver la séquence Docker et les vérifications d'identité. Le Jenkinsfile livré cible Windows.
