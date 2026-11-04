param(
  [Parameter(Mandatory = $true)]
  [string]$Project,
  [string]$Region = 'asia-southeast1',
  [string]$Zone = 'asia-southeast1-c',
  [string]$Bucket = '',
  [string]$Repository = 'spatial-atlas',
  [string]$Disk = 'spatial-atlas-da3-models',
  [string]$Template = 'spatial-atlas-da3-a100-v1',
  [string]$ControllerServiceAccount = 'spatial-atlas-controller',
  [string]$WorkerServiceAccount = 'spatial-atlas-worker',
  [string]$CloudRunService = 'spatial-atlas-api'
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not $Bucket) { $Bucket = "$Project-spatial-atlas" }
$ProjectNumber = gcloud projects describe $Project --format='value(projectNumber)'
$ControllerEmail = "$ControllerServiceAccount@$Project.iam.gserviceaccount.com"
$WorkerEmail = "$WorkerServiceAccount@$Project.iam.gserviceaccount.com"

gcloud services enable compute.googleapis.com run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com storage.googleapis.com iam.googleapis.com --project=$Project

if (-not (gcloud artifacts repositories describe $Repository --project=$Project --location=$Region --format='value(name)' 2>$null)) {
  gcloud artifacts repositories create $Repository --project=$Project --location=$Region --repository-format=docker --description='Isolated spatial reconstruction images'
}
if (-not (gcloud storage buckets describe "gs://$Bucket" --project=$Project 2>$null)) {
  gcloud storage buckets create "gs://$Bucket" --project=$Project --location=$Region --uniform-bucket-level-access
}
foreach ($Account in @($ControllerServiceAccount, $WorkerServiceAccount)) {
  if (-not (gcloud iam service-accounts describe "$Account@$Project.iam.gserviceaccount.com" --project=$Project --format='value(email)' 2>$null)) {
    gcloud iam service-accounts create $Account --project=$Project --display-name=$Account
  }
}

gcloud projects add-iam-policy-binding $Project --member="serviceAccount:$ControllerEmail" --role='roles/compute.instanceAdmin.v1' --condition=None --quiet
gcloud projects add-iam-policy-binding $Project --member="serviceAccount:$ControllerEmail" --role='roles/storage.objectAdmin' --condition=None --quiet
gcloud iam service-accounts add-iam-policy-binding $ControllerEmail --project=$Project --member="serviceAccount:$ControllerEmail" --role='roles/iam.serviceAccountTokenCreator' --quiet
gcloud iam service-accounts add-iam-policy-binding $WorkerEmail --project=$Project --member="serviceAccount:$ControllerEmail" --role='roles/iam.serviceAccountUser' --quiet
gcloud projects add-iam-policy-binding $Project --member="serviceAccount:$WorkerEmail" --role='roles/storage.objectAdmin' --condition=None --quiet
gcloud projects add-iam-policy-binding $Project --member="serviceAccount:$WorkerEmail" --role='roles/compute.instanceAdmin.v1' --condition=None --quiet

gcloud storage cp "$Root/service/worker.py" "gs://$Bucket/spatial-runtime/worker.py" --project=$Project
gcloud storage cp "$Root/scripts/worker-bootstrap.sh" "gs://$Bucket/spatial-runtime/worker-bootstrap.sh" --project=$Project

if (-not (gcloud compute disks describe $Disk --project=$Project --zone=$Zone --format='value(name)' 2>$null)) {
  gcloud compute disks create $Disk --project=$Project --zone=$Zone --size=80GB --type=pd-balanced
}
if (gcloud compute instance-templates describe $Template --project=$Project --format='value(name)' 2>$null) {
  throw "Instance template $Template already exists. Refusing to replace it; choose a new versioned name."
}
gcloud compute instance-templates create $Template --project=$Project `
  --machine-type=a2-ultragpu-1g --maintenance-policy=TERMINATE `
  --provisioning-model=SPOT --instance-termination-action=DELETE `
  --image-family=common-cu129-ubuntu-2204-nvidia-580 `
  --image-project=deeplearning-platform-release --boot-disk-size=60GB `
  --boot-disk-type=pd-standard `
  --disk="name=$Disk,device-name=$Disk,mode=rw,auto-delete=no" `
  --metadata-from-file="startup-script=$Root/scripts/worker-startup.sh" `
  --service-account=$WorkerEmail --scopes=https://www.googleapis.com/auth/cloud-platform `
  --tags=spatial-atlas-worker

gcloud builds submit $Root --project=$Project --config="$Root/cloudbuild.yaml" --substitutions="_REGION=$Region,_REPOSITORY=$Repository"
$Image = "$Region-docker.pkg.dev/$Project/$Repository/controller:latest"
gcloud run deploy $CloudRunService --project=$Project --region=$Region --image=$Image `
  --service-account=$ControllerEmail --execution-environment=gen2 `
  --set-env-vars="GCP_PROJECT=$Project,GCS_BUCKET=$Bucket,WORKER_ZONE=$Zone,WORKER_TEMPLATE=$Template,WORKER_SERVICE_ACCOUNT=$WorkerEmail,CONTROLLER_SERVICE_ACCOUNT=$ControllerEmail" `
  --memory=512Mi --cpu=1 --min=0 --max=5 --timeout=120 --no-allow-unauthenticated

gcloud run services describe $CloudRunService --project=$Project --region=$Region --format='value(status.url)'
