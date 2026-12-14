// Deployment configuration only. Requires an existing secured Azure environment.
// This file does not provision paid data services or deploy automatically.
param location string = resourceGroup().location
param environmentName string
param backendImage string
param frontendImage string
param keyVaultName string
param databaseSecretName string = 'peopleops-database-url'
param identityName string

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' existing = {
  name: environmentName
}
resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: identityName
}
resource vault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}
resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'peopleops-api'
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {'${identity.id}': {}}
  }
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {external: false, targetPort: 8000, transport: 'http', allowInsecure: false}
      secrets: [{name: 'database-url', keyVaultUrl: '${vault.properties.vaultUri}secrets/${databaseSecretName}', identity: identity.id}]
    }
    template: {
      containers: [{
        name: 'api'
        image: backendImage
        resources: {cpu: json('0.5'), memory: '1Gi'}
        env: [{name: 'DATABASE_URL', secretRef: 'database-url'}, {name: 'LLM_PROVIDER', value: 'extractive'}]
        probes: [{type: 'Readiness', httpGet: {path: '/health', port: 8000}, initialDelaySeconds: 10}]
      }]
      scale: {minReplicas: 1, maxReplicas: 1}
    }
  }
}
output backendFqdn string = api.properties.configuration.ingress.fqdn
output frontendImageToBuild string = frontendImage
