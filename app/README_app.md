``` mermaid
flowchart TD
    classDef heavy fill:#f9f,stroke:#333,stroke-width:2px;
    classDef light fill:#cfc,stroke:#333,stroke-width:2px;
    classDef model fill:#ff9,stroke:#333,stroke-width:4px;

    A([Start]) --> B[Select input source<br/>VideoSourceConfig]
    B --> C[Open stream / file]
    C --> D{Next raw frame?}

    D -- No --> Z([End])
    D -- Yes --> E[Capture Frame]
    
    E --> F[Create <b>Frame</b> object<br/>stores original np.ndarray]:::heavy
    F --> G[Add to <b>FrameChunk</b>]:::heavy
    G --> H{Is Chunk full?}

    H -- No --> D
    H -- Yes --> I[<b>YOLOv8 Inference</b><br/>Auto-resize & Batch process]:::model

    I --> J[Generate <b>ChunkDetections</b><br/>contains list of FrameDetections]
    J --> K{Iterate FrameDetections}

    K -- No more frames --> D
    K -- Next FrameDet --> L{Has Person?}

    L -- No --> K
    L -- Yes --> M[Draw BBoxes on Original Image]
    
    M --> O[Create <b>ScreenshotWithDetections</b><br/>Heavy container with image]:::heavy
    O --> P[Convert to <b>SecurityEvent</b><br/>Create Light DTO]:::light
    
    P --> Q[<b>Clear Memory</b><br/>ScreenshotWithDetections.clear_memory]
    Q --> R[Send Notification / Log to DB<br/>Payload: <b>SecurityEvent</b>]:::light

    R --> K
```