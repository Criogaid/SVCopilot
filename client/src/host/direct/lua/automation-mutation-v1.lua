-- 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
local function matchingAutomationPoints(expected, actual, tolerance, subset)
  if not subset and #expected ~= #actual then return false end
  local index = 1
  for _, point in ipairs(actual) do
    while subset and expected[index] and expected[index].blick < point.blick do index = index + 1 end
    local match = expected[index]
    if not match or match.blick ~= point.blick or math.abs(match.value - point.value) > tolerance then return false end
    index = index + 1
  end
  return true
end

local function matchingAutomationSamples(expected, actual, tolerance)
  for index, sample in ipairs(expected) do
    local value = actual[index]
    if not finiteAutomationNumber(value) or math.abs(value - sample.value) > tolerance then return false end
  end
  return true
end

local function readSamples(curve, expected)
  local blicks = {}
  for index, sample in ipairs(expected) do blicks[index] = sample.blick end
  return captureAutomationSamples(curve, blicks)
end

local function replaceAutomation(curve, plan, points, keepGoing)
  local firstError
  local function perform(method, ...)
    if not keepGoing then return method(curve, ...) end
    local ok, reason = pcall(method, curve, ...)
    if not ok and not firstError then firstError = reason end
  end
  perform(curve.remove, plan.from, plan.to + 1)
  for _, point in ipairs(points) do perform(curve.add, point.blick, point.value) end
  if firstError then error(firstError) end
end

local function applyAutomation(curve, plan)
  replaceAutomation(curve, plan, plan.planned)
  if plan.simplify ~= nil then curve:simplify(plan.from, plan.to, plan.simplify) end
end

local function verifyAutomation(curve, plan)
  local method = curve:getInterpolationMethod()
  local window = captureAutomationWindow(curve, plan.from, plan.to, ARGS.maxPoints, method, false)
  local simplified = plan.simplify ~= nil
  local samples = simplified and readSamples(curve, plan.planned) or {}
  local final = readSamples(curve, plan.final)
  -- 无效采样与 getter 抛错同样触发补偿，不能拿它生成插值验收证据。
  for _, value in ipairs(final) do
    assert(finiteAutomationNumber(value), "Invalid final Automation sample")
  end
  local passed = not window.nextFromBlick and method == plan.metadata.method
    and matchingAutomationPoints(plan.planned, window.points, plan.tolerance, simplified)
    and (not simplified or matchingAutomationSamples(plan.planned, samples, plan.tolerance + plan.simplify))
    and matchingAutomationSamples(plan.final, final, plan.fitTolerance)
  return { method = method, points = encodeSequence(window.points, #window.points),
    truncated = window.nextFromBlick ~= nil,
    samples = encodeSequence(samples, simplified and #plan.planned or 0),
    final = encodeSequence(final, #plan.final) }, passed
end

local function restoreAutomation(curve, plan, journal)
  replaceAutomation(curve, plan, journal, true)
end

local function readRestoredAutomation(curve, plan, index, journal)
  local method = curve:getInterpolationMethod()
  local window = captureAutomationWindow(curve, plan.from, plan.to, ARGS.maxPoints, method, true)
  local baseline = readSamples(curve, plan.baseline)
  local passed = not window.nextFromBlick and method == plan.metadata.method
    and matchingAutomationPoints(journal, window.points, plan.tolerance, false)
    and matchingAutomationPoints(plan.support, window.support, plan.tolerance, false)
    and matchingAutomationSamples(plan.baseline, baseline, plan.tolerance)
  return { index = index - 1, method = method, points = encodeSequence(window.points, #window.points),
    support = encodeSequence(window.support, #window.support), truncated = window.nextFromBlick ~= nil,
    baseline = encodeSequence(baseline, #plan.baseline) }, passed
end
