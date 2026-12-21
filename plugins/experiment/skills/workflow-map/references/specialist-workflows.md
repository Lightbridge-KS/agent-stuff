# Choose by the operation

## Imaging, privacy and logs

- **What does a DICOM tag mean?** `radiology/dicom-standard` supplies the
  definition and a citation. **What value is in a file?** `radiology/dcmtk`
  covers local inspection and DIMSE commands.
- For an Orthanc REST resource, use `radiology/orthanc-api`. For a volume
  in a running 3D Slicer scene, use `radiology/slicer-cli`. An example
  request can use placeholders without contacting a server.
- For local redaction of text, images or burned-in DICOM pixels, use
  `privacy/deidentify`. DICOM headers need separate handling with
  `radiology/dcmtk`. For a policy question, check the standard. A pixel
  scan alone cannot establish that a file is safe to share.
- Start with `coding/logging-guide` for application logging. Add
  `medical-ai/aisamd-logging-guide` for a Linux medical AI system's log
  design and audit trail. Use `medical-ai/medlog-ref` for the fields and
  conformance of a MedLog event.

## Documents and media

- Existing document to Markdown goes through `documents/parse-to-md`.
  Markdown to Word goes through `documents/md-to-docx`. Editing an
  existing Word file needs a document editor. Check the active providers.
- For a Keynote deck on macOS, use `experiment/keynote`. For an image
  asset, check `creative/image-gen` and its service requirements. Confirm
  the intended format before suggesting a deck workflow.

## Agent setup

- Deciding whether an instruction belongs in a skill or who maintains
  it calls for `productivity/skill-taxonomy`. Checking whether an upstream
  skill matches its installed binary calls for `lightbridge/skill-vendor`.
- For personal project settings, use `lightbridge/lightbridge-config`.
  For relationships between repos, use `lightbridge/repo-graph`. For
  personal API key injection, use `lightbridge/llm-keys` without requesting
  or displaying key values.
- For agent configuration across devices, use `lightbridge/fleet-sync`.
  A status question never authorizes a sync.
