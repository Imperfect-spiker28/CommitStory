pipeline {
  agent any
  stages {
    stage('CommitStory') {
      steps { sh 'pip install -e . pytest && pytest -q' }
    }
  }
}
