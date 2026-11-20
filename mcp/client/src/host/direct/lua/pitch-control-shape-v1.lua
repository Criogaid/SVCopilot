local function pitchControlShape(control, maxPoints)
  local shape = { positionBlick = control:getPosition(), pitchSemitone = control:getPitch(), kind = "point" }
  if control.getPoints then
    local points = control:getPoints()
    if #points > maxPoints then return nil, #points end
    shape.kind, shape.points = "curve", points
  end
  return shape
end
