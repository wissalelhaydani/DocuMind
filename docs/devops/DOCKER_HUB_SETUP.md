# Docker Hub

Dans Docker Hub, créer le dépôt `documind-ai` dans l'espace de noms choisi. Sélectionner la visibilité autorisée. Créer un jeton d'accès dédié à Jenkins avec les droits de lecture et d'écriture nécessaires. Le secret reste dans Jenkins.

Dans **Manage Jenkins → Credentials**, ajouter un credential **Username with password**. Le champ utilisateur contient le nom de connexion Docker Hub. Le champ mot de passe reçoit le jeton d'accès. Utiliser l'identifiant `dockerhub-credentials` ou renseigner son équivalent lors du build.

Jenkins transmet le jeton via l'entrée standard de `docker login`. Il publie une image identifiée par numéro de build et commit court, puis effectue un pull du même tag et compare l'identifiant de l'image.

Si Docker Hub renvoie `unauthorized: incorrect username or password`, vérifier que le compte du credential correspond à l'espace de noms autorisé et remplacer le jeton dans Jenkins s'il a expiré, a été révoqué ou a été mal saisi. Pour un login réussi suivi d'un refus de publication, vérifier le droit d'écriture et l'accès au dépôt.
