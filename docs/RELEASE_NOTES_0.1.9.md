# SpaghUI 0.1.9

## Image generation

- **MOSS Fast** is an optional CUDA mode for MOSS-Image INT8 ConvRot. Turn it
  on in **Load Diffusion Model**. It is off by default and saved with the
  workflow. With the same seed, small details can differ. In one RTX 4060 Ti
  test at 1152 × 896, 40 steps, Euler / Simple and CFG 3, KSampler time fell
  from 101.95 s to 42.68 s. This measures sampling only.
- **Krea 2 Turbo and Raw** now support FP8 and FP8 Scaled checkpoints in
  existing KSampler workflows. SpaghUI falls back to BF16 when FP8 operations
  are unavailable and reports other GPU errors, including out-of-memory
  failures. Thanks to [@tritant](https://github.com/tritant) for
  [#38](https://github.com/orion4d/SpaghUI/pull/38).

## Workflow submission and editing

- In **MaskPro**, enable **Run after save** to queue the workflow after saving
  the mask and layers. In **SAM 3.1 Interactive**, choose **Apply & run** to
  queue it after applying the points and rectangles. Both editors wait for
  queue confirmation before closing. If submission fails, the editor shows
  the reason and keeps your edits so you can retry.
- Extension authors can use `await context.submitWorkflow()` to get the job
  ID and state when the queue accepts a workflow. Execution continues in the
  background. Existing extensions can keep using `runWorkflow()`. A delayed
  response no longer overwrites parameters edited after submission. Thanks
  to [@tritant](https://github.com/tritant) for reporting
  [#39](https://github.com/orion4d/SpaghUI/issues/39).

## Windows downloads and updates

SpaghUI now uses native Windows certificate validation for the custom node
registry, pack installation, model downloads and application updates. This
fixes the GitHub certificate error seen on some Windows installations while
keeping certificate and hostname checks enabled.

## Install or update

Back up your workflows and MaskPro projects. Python dependencies are unchanged
from 0.1.8. If an older installation cannot reach GitHub, download the two
files below in your browser and verify the ZIP against the SHA-256 checksum.
For a managed ZIP installation, use **Settings → Updates → Choose local ZIP**
and select the archive. For a Git clone on `main`, close SpaghUI and run
`git pull --ff-only` from the project folder.

- **SpaghUI-0.1.9-Windows-x64.zip**
- **SpaghUI-0.1.9-SHA256SUMS.txt**

For a new Windows installation, extract the ZIP into a writable folder,
run **installer_windows.bat**, then **lancer_windows.bat**. Model weights
are separate.

[Windows installation](https://github.com/orion4d/SpaghUI/blob/0.1.9/README.md#install-on-windows) · [Linux installation](https://github.com/orion4d/SpaghUI/blob/0.1.9/README.md#install-on-linux) · [Updates and rollback](https://github.com/orion4d/SpaghUI/blob/0.1.9/docs/UPDATES.md)
