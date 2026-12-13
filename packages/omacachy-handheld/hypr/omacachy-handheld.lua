-- Handheld Game Mode session on Workspace 10 (key 0) alongside Desktop 1-9.
hl.config({
  misc = { vrr = 2 },
  render = { direct_scanout = 1 },
})

-- Keep Desktop 1 and Game Mode (10) persistent so occupied cycling toggles
-- cleanly between Desktop 1-9 and Game Mode without getting stuck when 1 is empty.
for _, ws in ipairs({ "1", "10" }) do
  hl.workspace_rule({
    workspace = ws,
    persistent = true,
  })
end

-- GPD Win Mini Mouse-mode cursor and InputPlumber virtual pointer are slow at
-- default libinput sensitivity.
for _, name in ipairs({ "--mouse-for-windows-1", "inputplumber-mouse" }) do
  hl.device({
    name = name,
    sensitivity = 0.85,
    accel_profile = "flat",
  })
end

o.bind("SUPER + ALT + LEFT", "Previous workspace", hl.dsp.focus({ workspace = "m-1" }))
o.bind("SUPER + ALT + RIGHT", "Next workspace", hl.dsp.focus({ workspace = "m+1" }))

o.window({ class = "^gamescope$" }, {
  workspace = "10",
  fullscreen = true,
  idle_inhibit = "fullscreen",
})

o.launch_on_start("omacachy-handheld-ws-guard")
o.launch_on_start("omacachy-handheld-gamemode")
