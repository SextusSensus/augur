param(
  [string]$Project='project-8e475b68-ec55-4b20-a2d',
  [string]$Bucket='project-8e475b68-ec55-4b20-a2d-hy-pano-2',
  [string]$Zone='asia-southeast1-c',
  [string]$Disk='worldgen-a100-models',
  [string]$Template='worldgen-a100-v1'
)
$Repo = Split-Path -Parent $PSScriptRoot
gcloud storage cp "$Repo\service\worldgen_worker.py" "gs://$Bucket/runtime/worldgen_worker.py" --project=$Project
gcloud storage cp "$Repo\scripts\worldgen-bootstrap.sh" "gs://$Bucket/runtime/worldgen-bootstrap.sh" --project=$Project
if (-not (gcloud compute disks describe $Disk --project=$Project --zone=$Zone --format='value(name)' 2>$null)) {
  gcloud compute disks create $Disk --project=$Project --zone=$Zone --size=100GB --type=pd-balanced
}
if (gcloud compute instance-templates describe $Template --project=$Project --format='value(name)' 2>$null) {
  gcloud compute instance-templates delete $Template --project=$Project --quiet
}
gcloud compute instance-templates create $Template --project=$Project --machine-type=a2-ultragpu-1g --maintenance-policy=TERMINATE --provisioning-model=SPOT --instance-termination-action=DELETE --image-family=common-cu129-ubuntu-2204-nvidia-580 --image-project=deeplearning-platform-release --boot-disk-size=60GB --boot-disk-type=pd-standard --disk="name=$Disk,device-name=$Disk,mode=rw,auto-delete=no" --metadata-from-file="startup-script=$Repo\scripts\worldgen-startup.sh" --scopes=https://www.googleapis.com/auth/cloud-platform --tags=aetheria-ephemeral-worldgen

