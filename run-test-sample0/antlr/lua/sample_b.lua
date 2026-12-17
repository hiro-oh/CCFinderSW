local function accumulate_values(values)
  local total = 0
  for _, value in ipairs(values) do
    if value > 0 then
      total = total + value * 2
    else
      total = total - value
    end
  end
  return total
end

local function print_report(values)
  local result = accumulate_values(values)
  print("value=" .. result)
end

print_report({1, -2, 3, 4})
print_report({5, 6, -7, 8})
