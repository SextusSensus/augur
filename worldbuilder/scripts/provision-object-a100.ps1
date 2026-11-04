param([string]$Project='project-8e475b68-ec55-4b20-a2d',[string]$Bucket='project-8e475b68-ec55-4b20-a2d-hy-pano-2',[string]$Zone='asia-southeast1-c',[string]$Disk='aetheria-object-models',[string]$Template='aetheria-object-l4-v1',[string]$MachineType='g2-standard-12')
$ErrorActionPreference='Stop'
$Repo=Split-Path -Parent $PSScriptRoot
gcloud storage cp "$Repo\service\object_worker.py" "gs://$Bucket/runtime/object_worker.py" --project=$Project
gcloud storage cp "$Repo\scripts\object-bootstrap.sh" "gs://$Bucket/runtime/object-bootstrap.sh" --project=$Project
$DiskFound=gcloud compute disks list --project=$Project --filter="name=$Disk AND zone:($Zone)" --format='value(name)'
if(-not $DiskFound){gcloud compute disks create $Disk --project=$Project --zone=$Zone --size=400GB --type=pd-standard}
$TemplateFound=gcloud compute instance-templates list --project=$Project --filter="name=$Template" --format='value(name)'
if($TemplateFound){gcloud compute instance-templates delete $Template --project=$Project --quiet}
gcloud compute instance-templates create $Template --project=$Project --machine-type=$MachineType --maintenance-policy=TERMINATE --provisioning-model=SPOT --instance-termination-action=DELETE --image-family=common-cu129-ubuntu-2204-nvidia-580 --image-project=deeplearning-platform-release --boot-disk-size=80GB --boot-disk-type=pd-standard --disk="name=$Disk,device-name=$Disk,mode=rw,auto-delete=no" --metadata-from-file="startup-script=$Repo\scripts\object-startup.sh" --scopes=https://www.googleapis.com/auth/cloud-platform --tags=aetheria-ephemeral-object
