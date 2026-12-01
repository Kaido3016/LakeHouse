using '../main.bicep'

param location = 'eastus2'
param resourceGroupName = 'rg-mlops-workshop'
param baseName = 'rzmlops804'
param amlWorkspaceName = 'aml-rzmlops804-7fubxe35du7ns'
param databricksWorkspaceName = 'dbw-rzmlops804-7fubxe35du7ns'
param databricksManagedResourceGroupName = 'dbw-rzmlops804-7fubxe35du7ns-managed-rg'
param storageAccountName = 'strzmlops8047fubxe35'
param keyVaultName = 'kv-rzmlops804-7fubxe35'
param containerRegistryName = 'acrrzmlops8047fubxe35'
param applicationInsightsName = 'appi-rzmlops804-7fubxe35du7ns'
param tags = {
  solution: 'databricks-azureml-mlops-workshop'
  environment: 'workshop'
  owner: 'roeyzalta@microsoft.com'
  managedBy: 'bicep'
}
