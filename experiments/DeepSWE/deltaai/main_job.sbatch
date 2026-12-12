#!/bin/bash
# Main DeepSWE serving job: Qwen3.8-27B, then LAR-27B, on one GH200, driven by the laptop (orchestrate.sh).
#
# This wrapper only holds the Slurm request. The work is $BASE/scripts/serve_models.sh, read from disk when the job
# starts, so it can be fixed while the job is queued. Submit from /work/hdd/YOUR_PROJECT/$USER/scripts:
#   sbatch main_job.sbatch
#   sbatch --export=ALL,ONLY_MODELS=LAR-27B main_job.sbatch    # one model only (orchestrate.sh resubmits this way)
# Users can lower a pending job's time limit (scontrol update JobId=<id> TimeLimit=...) but not raise it,
# so it asks for ghx4's maximum. The job ends itself when the laptop is done or gone, so unused hours aren't billed.
#
#SBATCH --job-name=deepswe-serve
#SBATCH --account=YOUR_ACCOUNT
#SBATCH --partition=ghx4
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gpus-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=110g
#SBATCH --time=48:00:00
#SBATCH --output=/work/hdd/YOUR_PROJECT/%u/logs/serve-%j.out

exec bash "/work/hdd/YOUR_PROJECT/$USER/scripts/serve_models.sh"
