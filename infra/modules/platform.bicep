param location string
param amlWorkspaceName string
param databricksWorkspaceName string
param databricksManagedResourceGroupName string
param storageAccountName string
param keyVaultName string
param containerRegistryName string
param applicationInsightsName string
param tags object

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    accessTier: 'Hot'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: true
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enablePurgeProtection: true
    enableSoftDelete: true
    publicNetworkAccess: 'Enabled'
    sku: {
      family: 'A'
      name: 'standard'
    }
  }
}

resource applicationInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: applicationInsightsName
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    Flow_Type: 'Bluefield'
    Request_Source: 'rest'
  }
}

resource containerRegistry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: containerRegistryName
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    publicNetworkAccess: 'Enabled'
  }
}

resource amlWorkspace 'Microsoft.MachineLearningServices/workspaces@2025-06-01' = {
  name: amlWorkspaceName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'Databricks + Azure ML MLOps Workshop'
    description: 'MLflow tracking, release registry, and managed serving for Databricks-trained models.'
    applicationInsights: applicationInsights.id
    containerRegistry: containerRegistry.id
    keyVault: keyVault.id
    storageAccount: storage.id
    hbiWorkspace: false
    publicNetworkAccess: 'Enabled'
    managedNetwork: {
      isolationMode: 'Disabled'
    }
  }
}

resource databricksWorkspace 'Microsoft.Databricks/workspaces@2026-01-01' = {
  name: databricksWorkspaceName
  location: location
  tags: tags
  sku: {
    name: 'premium'
  }
  properties: {
    computeMode: 'Hybrid'
    managedResourceGroupId: subscriptionResourceId(
      'Microsoft.Resources/resourceGroups',
      databricksManagedResourceGroupName
    )
    parameters: {
      enableNoPublicIp: {
        value: false
      }
      requireInfrastructureEncryption: {
        value: false
      }
    }
  }
}

output amlWorkspaceName string = amlWorkspace.name
output amlWorkspaceId string = amlWorkspace.id
output databricksWorkspaceName string = databricksWorkspace.name
output databricksWorkspaceId string = databricksWorkspace.id
