# Kubernetes (Day 7-8)

Tiga service (`model-service`, `backend`, `frontend`) berjalan di klaster lokal `kind`.
`model-service` dan `backend` memakai HPA (autoscaling CPU). Cache model memakai PVC bersama.

RAM WSL terbatas (~5,7 GiB): matikan Docker Compose sebelum menjalankan klaster, dan
`model-service` dibatasi maksimal 2 replika.

## 1. Pasang kubectl dan kind (sekali saja, di WSL)

    curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
    sudo install -m 0755 kubectl /usr/local/bin/kubectl
    curl -Lo kind https://github.com/kubernetes-sigs/kind/releases/latest/download/kind-linux-amd64
    sudo install -m 0755 kind /usr/local/bin/kind
    kubectl version --client && kind version

## 2. Siapkan image dan klaster

    docker compose -f docker/docker-compose.yml -f docker/docker-compose.monitoring.yml down
    docker compose -f docker/docker-compose.yml build
    kind create cluster --config k8s/kind-config.yaml
    kind load docker-image ringkasbencana-model-service:latest ringkasbencana-backend:latest ringkasbencana-frontend:latest --name ringkasbencana

## 3. Pasang metrics-server (agar HPA bisa membaca CPU)

    kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
    kubectl -n kube-system patch deployment metrics-server --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'

(`--kubelet-insecure-tls` dibutuhkan karena kind memakai sertifikat kubelet sendiri.)

## 4. Deploy

    kubectl apply -k k8s/
    kubectl -n ringkasbencana get pods -w

Start pertama `model-service` mengunduh model (~1 GB) ke PVC dan bisa makan beberapa menit.
Setelah semua pod `Running` dan `READY 1/1`, buka http://localhost:8501.

## 5. Amati HPA

    kubectl -n ringkasbencana get hpa -w
    kubectl -n ringkasbencana top pods

Kolom TARGETS bernilai `<unknown>` selama ~1 menit pertama sampai metrics-server siap.

## Bersih-bersih

    kubectl delete -k k8s/
    kind delete cluster --name ringkasbencana
