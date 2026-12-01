targetScope = 'subscription'

@description('Azure region shared by Databricks and Azure ML.')
param location string = 'eastus2'

@description('Resource group that contains the workshop platform.')
param resourceGroupName string = 'rg-mlops-workshop'

@description('Short, globally reusable workload name.')
param baseName string = 'mlopsworkshop'

@description('Azure Machine Learning workspace name.')
param amlWorkspaceName string = 'aml-${baseName}-${take(uniqueString(subscription().id, resourceGroupName), 8)}'

@description('Azure Databricks workspace name.')
param databricksWorkspaceName string = 'dbw-${baseName}-${take(uniqueString(subscription().id, resourceGroupName), 8)}'

@description('Databricks managed resource group name.')
param databricksManagedResourceGroupName string = '${databricksWorkspaceName}-managed-rg'

@description('Storage account name; 3-24 lowercase alphanumeric characters.')
param storageAccountName string = take(toLower(replace('st${baseName}${uniqueString(subscription().id, resourceGroupName)}', '-', '')), 24)

@description('Key Vault name.')
param keyVaultName string = take('kv-${baseName}-${take(uniqueString(subscription().id, resourceGroupName), 8)}', 24)

@description('Azure Container Registry name.')
param containerRegistryName string = take(toLower(replace('acr${baseName}${uniqueString(subscription().id, resourceGroupName)}', '-', '')), 50)

@description('Application Insights component name.')
param applicationInsightsName string = 'appi-${baseName}-${take(uniqueString(subscription().id, resourceGroupName), 8)}'

@description('Resource tags applied consistently to every workshop resource.')
param tags object = {
  solution: 'databricks-azureml-mlops-workshop'
  environment: 'workshop'
  managedBy: 'bicep'
}

resource resourceGroup 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

module platform './modules/platform.bicep' = {
  name: 'mlops-platform'
  scope: resourceGroup
  params: {
    location: location
    amlWorkspaceName: amlWorkspaceName
    databricksWorkspaceName: databricksWorkspaceName
    databricksManagedResourceGroupName: databricksManagedResourceGroupName
    storageAccountName: storageAccountName
    keyVaultName: keyVaultName
    containerRegistryName: containerRegistryName
    applicationInsightsName: applicationInsightsName
    tags: tags
  }
}

output resourceGroupName string = resourceGroup.name
output amlWorkspaceName string = platform.outputs.amlWorkspaceName
output amlWorkspaceId string = platform.outputs.amlWorkspaceId
output databricksWorkspaceName string = platform.outputs.databricksWorkspaceName
output databricksWorkspaceId string = platform.outputs.databricksWorkspaceId
