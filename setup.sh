echo "Activate venv"
source venv/bin/activate

echo "Deploy cassandra cluster"
kubectl apply -f k8s/rbd-cassandra.yaml

echo "Waiting for pods"
sleep 30

kubectl get pods
