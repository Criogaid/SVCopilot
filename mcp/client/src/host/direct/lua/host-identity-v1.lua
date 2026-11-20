local function hostIdentityV1()
  local info = SV:getHostInfo()
  return {
    version = 1, program = "hostIdentityV1", kind = "read",
    project = captureProjectWitness(SV:getProject()),
    data = { hostName = info.hostName, hostVersion = info.hostVersion },
  }
end

return hostIdentityV1()
