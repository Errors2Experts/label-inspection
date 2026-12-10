
"use strict";
/* =========================================================
   LABEL INSPECTION
   Django REST Framework integration
========================================================= */

(() => {
    // -----------------------------------------------------
    // API CONFIGURATION
    // -----------------------------------------------------

    const API_BASE = "/api/inspections/inspections/";
    const COMPLIANCE_API_BASE = "/api/compliance/results/";
    const PRODUCTS_API_BASE = "/api/products/products/";

    const MAX_IMAGE_SIZE = 10 * 1024 * 1024;
    const MAX_IMAGES = 4;

    const ALLOWED_IMAGE_TYPES = [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
        "image/bmp",
        "image/tiff"
    ];

    // -----------------------------------------------------
    // DOM ELEMENTS
    // -----------------------------------------------------

    const $ = (selector) => document.querySelector(selector);

    const $$ = (selector) => [...document.querySelectorAll(selector)];

    const elements = {
        notice: $("#notice"),

        productId: $("#productId"),
        imageOnly: $("#imageOnly"),
        createInspection: $("#createInspection"),

        imageInspectionNumber: $("#imageInspectionNumber"),
        imageProductName: $("#imageProductName"),
        catalogueReferenceImages: $("#catalogueReferenceImages"),

        images: $("#images"),
        uploadArea: $("#uploadArea"),
        imagePreview: $("#imagePreview"),
        imageSelectionInfo: $("#imageSelectionInfo"),
        uploadImages: $("#uploadImages"),

        extractInspectionNumber: $("#extractInspectionNumber"),
        extractImageCount: $("#extractImageCount"),

        ocrStatus: $("#ocrStatus"),
        aiStatus: $("#aiStatus"),
        extractionOutput: $("#extractionOutput"),

        runExtraction: $("#runExtraction"),
        openVerification: $("#openVerification"),

        verifyInspectionNumber: $("#verifyInspectionNumber"),
        verificationStatus: $("#verificationStatus"),
        verificationFields: $("#verificationFields"),
        verificationForm: $("#verificationForm"),
        confirmVerification: $("#confirmVerification"),
        inspectorRemarks: $("#inspectorRemarks"),
        submitVerification: $("#submitVerification"),

        resultHeading: $("#resultHeading"),
        resultDescription: $("#resultDescription"),
        resultInspectionNumber: $("#resultInspectionNumber"),
        resultInspectionStatus: $("#resultInspectionStatus"),
        resultImageCount: $("#resultImageCount"),
        resultOutput: $("#resultOutput"),
        retryEvaluation: $("#retryEvaluation"),
        inspectorRemarks: $("#inspectorRemarks"),
        finishInspection: $("#finishInspection")
    };

    // -----------------------------------------------------
    // WORKFLOW STATE
    // -----------------------------------------------------

    const state = {
        currentStep: 1,
        inspectionId: null,
        inspectionNumber: null,
        inspectionStatus: null,
        productId: null,
        productName: "Image-only inspection",
        productDetails: null,
        productMatch: null,
        productMatchConfirmed: false,
        uploadedImages: [],
        aiData: {},
        verifiedData: null,
        detectedBarcodes: [],
        extractionCompleted: false,
        verificationCompleted: false,
        busy: false,
        complianceResultId: null,
        complianceResult: null,
    };

    // -----------------------------------------------------
    // INSPECTOR VERIFICATION FIELDS
    // Must match VerifiedInspectionData model fields.
    // -----------------------------------------------------

    const FIELD_DEFINITIONS = [
        {
            name: "product_name",
            label: "Product Name",
            type: "text"
        },
        
        {
            name: "product_category",
            label: "Product Category",
            type: "select",
            options: [
                "Bakery Products",
                "Beverages",
                "Cereals and Cereal Products",
                "Dairy",
                "Edible Oils and Fats",
                "Eggs and Egg Products",
                "Fish and Fish Products",
                "Fruits and Vegetable Products",
                "Infant Foods",
                "Meat and Meat Products",
                "Packaged Drinking Water",
                "Prepared and Convenience Foods",
                "Proprietary and Other Foods",
                "Sauces and Dressings",
                "Snacks and Savouries",
                "Special Dietary Foods",
                "Spices and Condiments",
                "Sweeteners and Honey",
                "Sweets and Confectionery"
            ]
        },
        {
            name: "veg_non_veg",
            label: "Veg / Non-Veg Symbol",
            type: "select",
            options: [
                {
                    value: "VEG",
                    label: "Vegetarian (Green Symbol)"
                },
                {
                    value: "NON_VEG",
                    label: "Non-Vegetarian (Brown Symbol)"
                },
                {
                    value: "NOT_DETECTED",
                    label: "Symbol Not Detected"
                },
                {
                    value: "UNCLEAR",
                    label: "Unclear - Manual Verification Required"
                }
            ]
        },

        {
            name: "brand",
            label: "Brand",
            type: "text"
        },
        {
            name: "mrp",
            label: "Maximum Retail Price (MRP)",
            type: "text"
        },
        {
            name: "net_quantity",
            label: "Net Quantity",
            type: "text"
        },
        {
            name: "manufacturing_date",
            label: "Manufacturing Date",
            type: "text"
        },
        {
            name: "best_before",
            label: "Best Before",
            type: "text"
        },
        {
            name: "expiry_date",
            label: "Expiry Date",
            type: "text"
        },
        {
            name: "batch_number",
            label: "Batch / Lot Number",
            type: "text"
        },
        {
            name: "storage_instructions",
            label: "Storage Instructions",
            type: "textarea"
        },
        {
            name: "ingredients",
            label: "Ingredients",
            type: "textarea"
        },
        {
            name: "fssai_license",
            label: "FSSAI License Number",
            type: "text"
        },
        {
            name: "manufacturer",
            label: "Manufacturer",
            type: "textarea"
        },
        {
            name: "packer",
            label: "Packer",
            type: "textarea"
        },
        {
            name: "importer",
            label: "Importer",
            type: "textarea"
        },
        {
            name: "other_declarations",
            label: "Other Declarations",
            type: "textarea"
        }
    ];


    const NUTRITION_FIELDS = [
        { name: "energy", label: "Energy" },
        { name: "protein", label: "Protein" },
        { name: "total_carbohydrate", label: "Total Carbohydrate" },
        { name: "total_fat", label: "Total Fat" },
        { name: "saturated_fat", label: "Saturated Fat" },
        { name: "trans_fat", label: "Trans Fat" },
        { name: "sugars", label: "Total Sugars" },
        { name: "added_sugars", label: "Added Sugars" },
        { name: "dietary_fiber", label: "Dietary Fibre" },
        { name: "sodium", label: "Sodium" },
        { name: "cholesterol", label: "Cholesterol" },
        { name: "vitamin_a", label: "Vitamin A" },
        { name: "vitamin_c", label: "Vitamin C" },
        { name: "calcium", label: "Calcium" },
        { name: "iron", label: "Iron" }
    ];


    // -----------------------------------------------------
    // NOTIFICATIONS
    // -----------------------------------------------------

    function showNotice(message, type = "info") {
        if (!elements.notice) return;

        elements.notice.textContent = message;
        elements.notice.hidden = false;

        elements.notice.classList.remove(
            "notice-success",
            "notice-error",
            "notice-info"
        );

        elements.notice.classList.add(`notice-${type}`);

        elements.notice.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });
    }

    function hideNotice() {
        if (elements.notice) {
            elements.notice.hidden = true;
        }
    }

    function showError(message) {
        showNotice(message, "error");
    }

    function showSuccess(message) {
        showNotice(message, "success");
    }

    // -----------------------------------------------------
    // DJANGO CSRF SUPPORT
    // Uses Django session authentication on the same origin.
    // -----------------------------------------------------

    function getCookie(name) {
        const prefix = `${name}=`;

        const cookies = document.cookie.split(";");

        for (const cookie of cookies) {
            const trimmed = cookie.trim();

            if (trimmed.startsWith(prefix)) {
                return decodeURIComponent(
                    trimmed.substring(prefix.length)
                );
            }
        }

        return "";
    }

    function getCsrfToken() {
        return (
            getCookie("csrftoken") ||
            document.querySelector('meta[name="csrf-token"]')?.content ||
            document.querySelector(
                'input[name="csrfmiddlewaretoken"]'
            )?.value ||
            ""
        );
    }

    // -----------------------------------------------------
    // API REQUEST HELPER
    // -----------------------------------------------------

    async function apiRequest(path, options = {}) {
        const headers = new Headers(options.headers || {});

        headers.set("Accept", "application/json");

        const method = (options.method || "GET").toUpperCase();

        if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
            const csrfToken = getCsrfToken();

            if (csrfToken) {
                headers.set("X-CSRFToken", csrfToken);
            }
        }

        if (
            options.body &&
            !(options.body instanceof FormData) &&
            typeof options.body === "string"
        ) {
            headers.set("Content-Type", "application/json");
        }

        const response = await fetch(path, {
            ...options,
            method,
            headers,
            credentials: "same-origin"
        });

        const contentType =
            response.headers.get("content-type") || "";

        let data;

        if (contentType.includes("application/json")) {
            data = await response.json();
        } else {
            const text = await response.text();

            data = {
                detail: text.startsWith("<!DOCTYPE") ||
                    text.startsWith("<html")
                    ? "The server returned an HTML page instead of JSON. Check your login session and API URL."
                    : text || "The server returned an empty response."
            };
        }

        if (!response.ok) {
            const message = formatApiError(data, response.status);

            const error = new Error(message);
            error.status = response.status;
            error.data = data;

            throw error;
        }

        return data;
    }

    function formatApiError(data, statusCode) {
        if (data && typeof data.detail === "string") {
            return data.detail;
        }

        if (data && typeof data === "object") {
            const messages = [];

            for (const [field, errors] of Object.entries(data)) {
                const value = Array.isArray(errors)
                    ? errors.join(", ")
                    : typeof errors === "object"
                        ? JSON.stringify(errors)
                        : String(errors);

                messages.push(`${field}: ${value}`);
            }

            if (messages.length) {
                return messages.join("\n");
            }
        }

        return `Request failed with status ${statusCode}.`;
    }

    // -----------------------------------------------------
    // BUTTON LOADING STATE
    // -----------------------------------------------------

    function setButtonLoading(button, loading, message = "Processing...") {
        if (!button) return;

        if (loading) {
            if (!button.dataset.originalHtml) {
                button.dataset.originalHtml = button.innerHTML;
            }

            button.disabled = true;
            button.textContent = message;
        } else {
            button.disabled = false;

            if (button.dataset.originalHtml) {
                button.innerHTML = button.dataset.originalHtml;
                delete button.dataset.originalHtml;
            }
        }
    }

    // -----------------------------------------------------
    // WORKFLOW NAVIGATION
    // -----------------------------------------------------

    
    function goToStep(stepNumber) {
        if (stepNumber < 1 || stepNumber > 5) return;

        const panel = $(`[data-panel="${stepNumber}"]`);

        if (!panel) {
            console.error(`Panel ${stepNumber} was not found.`);
            return;
        }

        // Show the requested panel first.
        $$("[data-panel]").forEach((item) => {
            item.hidden = Number(item.dataset.panel) !== stepNumber;
        });

        state.currentStep = stepNumber;

        $$(".steps .step").forEach((button) => {
            const number = Number(button.dataset.step);

            button.classList.toggle("active", number === stepNumber);
            button.classList.toggle("completed", number < stepNumber);

            if (number === stepNumber) {
                button.setAttribute("aria-current", "step");
            } else {
                button.removeAttribute("aria-current");
            }

            button.disabled = number > getMaximumStep();
        });

            hideNotice();

            window.scrollTo({
                top: 0,
                behavior: "smooth"
        });
    }


    function getMaximumStep() {
        if (!state.inspectionId) return 1;
        if (!state.uploadedImages.length) return 2;
        if (!state.extractionCompleted) return 3;
        if (!state.verificationCompleted) return 4;

        return 5;
    }

    function enableStep(stepNumber) {
        const button = $(
            `.steps .step[data-step="${stepNumber}"]`
        );

        if (button) {
            button.disabled = false;
        }
    }

    function updateInspectionContext() {
        const number = state.inspectionNumber || "—";
        const product = state.productName || "—";

        if (elements.imageInspectionNumber) {
            elements.imageInspectionNumber.textContent = number;
        }

        if (elements.imageProductName) {
            elements.imageProductName.textContent = product;
        }

        if (elements.extractInspectionNumber) {
            elements.extractInspectionNumber.textContent = number;
        }

        if (elements.verifyInspectionNumber) {
            elements.verifyInspectionNumber.textContent = number;
        }

        if (elements.resultInspectionNumber) {
            elements.resultInspectionNumber.textContent = number;
        }

        if (elements.extractImageCount) {
            elements.extractImageCount.textContent =
                String(state.uploadedImages.length);
        }
    }

    function renderCatalogueReferenceImages() {
        const container = elements.catalogueReferenceImages;

        if (!container) return;

        container.innerHTML = "";

        const product = state.productDetails;

        if (!product) {
            container.innerHTML = `
                <p class="empty-state">
                    No catalogue images available.
                </p>
            `;
            return;
        }

        const imageFields = [
            { key: "front_image", label: "Front Image" },
            { key: "back_image", label: "Back Image" },
            { key: "left_image", label: "Left Image" },
            { key: "right_image", label: "Right Image" }
        ];

        const availableImages = imageFields.filter(
            item => product[item.key]
        );

        if (availableImages.length === 0) {
            container.innerHTML = `
                <p class="empty-state">
                    No catalogue images available for this product.
                </p>
            `;
            return;
        }

        availableImages.forEach(item => {
            const imageUrl = product[item.key];

            const imageCard = document.createElement("div");
            imageCard.className = "catalogue-reference-item";

            const image = document.createElement("img");
            image.src = imageUrl;
            image.alt = item.label;
            image.loading = "lazy";

            const label = document.createElement("span");
            label.className = "image-label";
            label.textContent = item.label;

            imageCard.appendChild(image);
            imageCard.appendChild(label);

            container.appendChild(imageCard);
        });
    }

    async function fetchProductDetails(productId) {
        return await apiRequest(
            `${PRODUCTS_API_BASE}${productId}/`
        );
    }

    // -----------------------------------------------------
    // STEP 1: CREATE INSPECTION
    //
    // POST /api/inspections/inspections/
    // Body: {"product": 1} or {"product": null}
    // -----------------------------------------------------

    async function createInspection() {
        if (state.busy) return;

        const imageOnly = elements.imageOnly.checked;

        const rawProductId = elements.productId.value.trim();

        let productId = null;

        if (!imageOnly) {
            if (!rawProductId) {
                showError(
                    "Enter an existing Product ID or select image-only inspection."
                );
                elements.productId.focus();
                return;
            }

            productId = Number(rawProductId);

            if (!Number.isSafeInteger(productId) || productId < 1) {
                showError("Enter a valid positive Product ID.");
                return;
            }
        }

        let productDetails = null;

        if (!imageOnly) {
            try {
                productDetails = await apiRequest(
                    `${PRODUCTS_API_BASE}${productId}/`
                );
            } catch (error) {
                showError(
                    `Unable to fetch product details: ${error.message}`
                );
                return;
            }
        }

        // Do not create a second inspection when the user comes back to Step 1.
        if (state.inspectionId) {
            showNotice(
                `Inspection ${state.inspectionNumber} is already created. Continue with Step 2.`,
                "info"
            );
            goToStep(2);
            return;
        }

        state.busy = true;
        setButtonLoading(
            elements.createInspection,
            true,
            "Creating..."
        );

        try {
            const payload = imageOnly
                ? { product: null, image_only: true }
                : { product: productId };

            const result = await apiRequest(API_BASE, {
                method: "POST",
                body: JSON.stringify(payload)
            });

            if (!result.id) {
                throw new Error(
                    "The API did not return an inspection ID."
                );
            }

            state.inspectionId = result.id;
            state.inspectionNumber = result.inspection_number;
            state.inspectionStatus = result.status;
            state.productId = productId;
            state.productDetails = productDetails;
            state.productName = imageOnly
                ? "Image-only inspection"
                : (productDetails?.name || `Product ID: ${productId}`);

            state.uploadedImages = [];
            state.extractionCompleted = false;
            state.verificationCompleted = false;
            state.aiData = {};
            state.verifiedData = null;

            updateInspectionContext();
            renderCatalogueReferenceImages();

            enableStep(2);
            goToStep(2);

            showSuccess(
                `Inspection ${state.inspectionNumber} created successfully.`
            );

        } catch (error) {
            console.error("Create inspection failed:", error);
            showError(error.message);

        } finally {
            state.busy = false;
            setButtonLoading(elements.createInspection, false);
        }
    }

    // -----------------------------------------------------
    // STEP 2: SELECT IMAGES + PREVIEW
    // -----------------------------------------------------

    function validateImageFiles(files) {
        if (!files.length) {
            return "Select at least one image.";
        }

        for (const file of files) {
            if (!file.type.startsWith("image/")) {
                return `${file.name} is not an image file.`;
            }

            if (
                ALLOWED_IMAGE_TYPES.length &&
                !ALLOWED_IMAGE_TYPES.includes(file.type)
            ) {
                return `${file.name} uses an unsupported image format.`;
            }

            if (files.length > MAX_IMAGES) {
                return `Select at most ${MAX_IMAGES} images per inspection.`;
            }

            if (file.size > MAX_IMAGE_SIZE) {
                return `${file.name} exceeds the 10 MB file-size limit.`;
            }

            if (file.size === 0) {
                return `${file.name} is empty.`;
            }
        }

        return null;
    }

    // -----------------------------------------------------
    // LIVE CAMERA CAPTURE (Step 2)
    // -----------------------------------------------------
    const camera = { stream: null, facing: "environment", count: 0 };

    function stopCamera() {
        if (camera.stream) {
            camera.stream.getTracks().forEach((track) => track.stop());
            camera.stream = null;
        }
        const video = $("#cameraVideo");
        if (video) video.srcObject = null;
    }

    async function startCamera() {
        stopCamera();
        const video = $("#cameraVideo");
        camera.stream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: { ideal: camera.facing },
                width: { ideal: 1920 },
                height: { ideal: 1080 },
            },
            audio: false,
        });
        video.srcObject = camera.stream;
        await video.play().catch(() => {});

        try {
            const devices = await navigator.mediaDevices.enumerateDevices();
            $("#switchCamera").hidden =
                devices.filter((d) => d.kind === "videoinput").length < 2;
        } catch (_) { /* optional */ }
    }

    async function openCamera() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            showError(
                "Live camera needs a secure connection (HTTPS or localhost) and a supported browser. " +
                "Use Choose Images instead."
            );
            return;
        }
        try {
            await startCamera();
            $("#cameraModal").hidden = false;
        } catch (error) {
            stopCamera();
            const denied = error && (error.name === "NotAllowedError" || error.name === "SecurityError");
            const missing = error && (error.name === "NotFoundError" || error.name === "OverconstrainedError");
            showError(
                denied
                    ? "Camera permission was denied. Allow camera access in the browser and try again."
                    : missing
                        ? "No camera was found on this device."
                        : `Unable to start the camera: ${error.message}`
            );
        }
    }

    function closeCamera() {
        stopCamera();
        const modal = $("#cameraModal");
        if (modal) modal.hidden = true;
    }

    function captureFromCamera() {
        const video = $("#cameraVideo");
        const canvas = $("#cameraCanvas");

        if (!video.videoWidth) {
            $("#cameraHint").textContent = "Camera is still starting. Try again in a moment.";
            return;
        }

        const existing = [...elements.images.files];
        if (existing.length >= MAX_IMAGES) {
            // The page notice is hidden behind the dialog, so show it here.
            $("#cameraHint").textContent =
                `You can add at most ${MAX_IMAGES} images per inspection. Tap Done to continue.`;
            return;
        }

        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

        canvas.toBlob((blob) => {
            if (!blob) {
                $("#cameraHint").textContent = "Could not capture the image. Please try again.";
                return;
            }
            camera.count += 1;
            const file = new File(
                [blob],
                `camera-capture-${Date.now()}-${camera.count}.jpg`,
                { type: "image/jpeg" }
            );
            const transfer = new DataTransfer();
            existing.forEach((f) => transfer.items.add(f));
            transfer.items.add(file);
            elements.images.files = transfer.files;
            renderImagePreviews();
            $("#cameraHint").textContent =
                `${transfer.files.length} photo(s) ready. Capture more or tap Done.`;
        }, "image/jpeg", 0.92);
    }

    function renderImagePreviews() {
        const files = [...elements.images.files];

        elements.imagePreview.replaceChildren();

        if (!files.length) {
            elements.imageSelectionInfo.textContent =
                "No images selected.";
            return;
        }

        const validationError = validateImageFiles(files);

        if (validationError) {
            elements.imageSelectionInfo.textContent = validationError;
            showError(validationError);
            return;
        }

        files.forEach((file, index) => {
            const card = document.createElement("div");
            card.className = "image-preview-card";

            const image = document.createElement("img");
            image.src = URL.createObjectURL(file);
            image.alt = `Selected label image ${index + 1}`;

            image.addEventListener("load", () => {
                URL.revokeObjectURL(image.src);
            }, { once: true });

            const name = document.createElement("p");
            name.textContent = file.name;

            const size = document.createElement("small");
            size.textContent =
                `${(file.size / (1024 * 1024)).toFixed(2)} MB`;

            card.append(image, name, size);
            elements.imagePreview.appendChild(card);
        });

        const totalSize = files.reduce(
            (sum, file) => sum + file.size,
            0
        );

        elements.imageSelectionInfo.textContent =
            `${files.length} image(s) selected · ` +
            `${(totalSize / (1024 * 1024)).toFixed(2)} MB total.`;

        hideNotice();
    }

    // -----------------------------------------------------
    // UPLOAD IMAGES
    //
    // POST /api/inspections/inspections/{id}/images/
    // Each request contains:
    // image: file
    // image_type: FRONT, BACK, SIDE, INGREDIENTS,
    //             NUTRITION or OTHER
    // -----------------------------------------------------

    async function uploadImages() {
        if (state.busy) return;

        if (!state.inspectionId) {
            showError("Create an inspection before uploading images.");
            return;
        }

        const files = [...elements.images.files];

        const validationError = validateImageFiles(files);

        if (validationError) {
            showError(validationError);
            return;
        }

        state.busy = true;

        setButtonLoading(
            elements.uploadImages,
            true,
            "Uploading..."
        );

        const uploaded = [];

        try {
            for (let index = 0; index < files.length; index++) {
                const file = files[index];

                const formData = new FormData();
                formData.append("image", file);

                // The first selected image is the front label.
                // Additional images are recorded as OTHER unless
                // a future UI allows choosing individual image types.
                formData.append(
                    "image_type",
                    ["FRONT", "BACK", "SIDE"][index] || "OTHER"
                );

                const result = await apiRequest(
                    `${API_BASE}${state.inspectionId}/images/`,
                    {
                        method: "POST",
                        body: formData
                    }
                );

                uploaded.push(result);
            }

            state.uploadedImages = uploaded;

            updateInspectionContext();

            elements.extractImageCount.textContent =
                String(uploaded.length);

            renderImageStatus();

            enableStep(3);
            goToStep(3);

            showSuccess(
                `${uploaded.length} image(s) uploaded successfully.`
            );

        } catch (error) {
            console.error("Image upload failed:", error);

            // Preserve successfully uploaded images if a later upload
            // fails, so they are not forgotten by the UI.
            state.uploadedImages = uploaded;
            updateInspectionContext();

            if (uploaded.length) {
                showError(
                    `${uploaded.length} image(s) uploaded successfully, ` +
                    `but another upload failed: ${error.message}. ` +
                    "Select only the remaining images and upload again."
                );
            } else {
                showError(error.message);
            }

        } finally {
            state.busy = false;
            setButtonLoading(elements.uploadImages, false);
        }
    }

    // -----------------------------------------------------
    // STEP 3: OCR + AI EXTRACTION
    //
    // OCR:
    // POST /api/inspections/inspections/{id}/ocr/
    //
    // AI:
    // POST /api/inspections/inspections/{id}/ai_analysis/
    // -----------------------------------------------------

    const IMAGE_STATUS_LABELS = {
        COMPLETED: "Completed",
        FAILED: "Failed",
        PROCESSING: "Processing...",
        PENDING: "Waiting",
    };

    // Per-image OCR status list on Step 3. `ocrResults` is optional.
    function renderImageStatus(ocrResults = null, fallback = "Uploaded") {
        const list = $("#imageStatusList");
        if (!list) return;

        const byImage = new Map();
        (ocrResults || []).forEach((r) => byImage.set(Number(r.inspection_image), r));

        list.replaceChildren();
        state.uploadedImages.forEach((image, index) => {
            const result = byImage.get(Number(image.id));
            const li = document.createElement("li");
            li.className = "image-status-item";

            const name = document.createElement("span");
            name.className = "image-status-name";
            name.textContent = `Image ${index + 1}` +
                (image.image_type ? ` (${image.image_type.toLowerCase()})` : "");

            const badge = document.createElement("span");
            const key = result ? result.status : "";
            badge.className = `image-status-badge ${key === "FAILED" ? "failed" : key === "COMPLETED" ? "done" : ""}`;
            badge.textContent = result
                ? (IMAGE_STATUS_LABELS[key] || key)
                : fallback;

            li.append(name, badge);

            if (result && result.status === "FAILED") {
                const reason = document.createElement("small");
                reason.className = "image-status-error";
                reason.textContent =
                    result.error_message || "OCR failed for this image.";
                li.appendChild(reason);
            }
            list.appendChild(li);
        });
        list.hidden = state.uploadedImages.length === 0;
    }

    function setProcessingStatus(element, message) {
        if (element) {
            element.textContent = message;
        }
    }

    function renderExtractionOutput(data) {
        if (elements.extractionOutput) {
            elements.extractionOutput.textContent =
                JSON.stringify(data, null, 2);
        }
    }

    async function runExtraction() {
        if (state.busy) return;

        if (!state.inspectionId) {
            showError("Create an inspection first.");
            return;
        }

        if (!state.uploadedImages.length) {
            showError("Upload at least one image before extraction.");
            return;
        }

        state.busy = true;
        state.extractionCompleted = false;

        elements.openVerification.disabled = true;
        $$('[data-panel="3"] [data-previous]').forEach((b) => { b.disabled = true; });

        setButtonLoading(
            elements.runExtraction,
            true,
            "Processing OCR..."
        );

        setProcessingStatus(elements.ocrStatus, "Processing...");
        setProcessingStatus(elements.aiStatus, "Waiting for OCR");
        renderImageStatus(null, "Processing...");

        try {
            // FIRST: OCR
            const ocrResult = await apiRequest(
                `${API_BASE}${state.inspectionId}/ocr/`,
                {
                    method: "POST"
                }
            );

            state.inspectionStatus =
                ocrResult.inspection_status || state.inspectionStatus;

            setProcessingStatus(
                elements.ocrStatus,
                `${ocrResult.succeeded ?? 0} succeeded, ` +
                `${ocrResult.failed ?? 0} failed`
            );

            renderExtractionOutput({
                stage: "OCR",
                ...ocrResult
            });
            renderImageStatus(ocrResult.results || []);

            const successfulOCR = Number(ocrResult.succeeded || 0);

            if (!successfulOCR) {
                const reasons = (ocrResult.results || [])
                    .map((r) => r.error_message)
                    .filter(Boolean);
                throw new Error(
                    "OCR did not succeed for any image. Check the uploaded images before retrying." +
                    (reasons.length ? ` (${[...new Set(reasons)].join("; ")})` : "")
                );
            }

            // SECOND: AI extraction
            setProcessingStatus(
                elements.aiStatus,
                "AI extraction in progress..."
            );

            setButtonLoading(
                elements.runExtraction,
                true,
                "Running AI extraction..."
            );

            const aiResult = await apiRequest(
                `${API_BASE}${state.inspectionId}/ai_analysis/`,
                {
                    method: "POST"
                }
            );

            if (
                !aiResult.structured_data ||
                typeof aiResult.structured_data !== "object"
            ) {
                throw new Error(
                    "AI extraction returned no structured label data."
                );
            }

            state.aiData = aiResult.structured_data;
            state.inspectionStatus =
                state.inspectionStatus === "FAILED"
                    ? state.inspectionStatus
                    : "VERIFICATION_PENDING";

            state.extractionCompleted = true;

            renderExtractionOutput({
                ocr: {
                    succeeded: ocrResult.succeeded,
                    failed: ocrResult.failed,
                    total_images: ocrResult.total_images
                },
                ai_analysis: aiResult
            });

            setProcessingStatus(
                elements.aiStatus,
                `Completed · Confidence: ${
                    aiResult.confidence ?? "Not provided"
                }`
            );

            elements.openVerification.disabled = false;

            enableStep(4);

            showSuccess(
                "OCR and AI extraction completed. Review the extracted fields before verification."
            );

        } catch (error) {
            console.error("Extraction failed:", error);

            setProcessingStatus(
                elements.aiStatus,
                "Failed: " + error.message
            );

            showError(error.message);

        } finally {
            $$('[data-panel="3"] [data-previous]').forEach((b) => { b.disabled = false; });
            state.busy = false;
            setButtonLoading(elements.runExtraction, false);
        }
    }

    // -----------------------------------------------------
    // STEP 4: BUILD EDITABLE VERIFICATION FIELDS
    // -----------------------------------------------------

    function findAIValue(fieldName, data) {
        if (!data || typeof data !== "object") {
            return "";
        }

        const aliases = {
            product_name: ["product_name", "productName", "name"],
            product_category: ["product_category","category","productCategory"],
            brand: ["brand", "brand_name", "brandName"],
            mrp: ["mrp", "maximum_retail_price", "max_retail_price"],
            net_quantity: [
                "net_quantity",
                "net_weight",
                "net_content",
                "quantity"
            ],
            manufacturing_date: [
                "manufacturing_date",
                "mfg_date",
                "manufacture_date"
            ],
            best_before: ["best_before", "best_before_period"],
            expiry_date: ["expiry_date", "expiration_date", "use_by"],
            batch_number: ["batch_number", "batch_no", "batch", "lot_number", "lot_no", "lot"],
            storage_instructions: ["storage_instructions", "storage", "storage_conditions"],
            ingredients: ["ingredients", "ingredient_list"],
            fssai_license: [
                "fssai_license",
                "fssai_license_number",
                "license_number"
            ],
            manufacturer: ["manufacturer", "manufactured_by"],
            packer: ["packer", "packed_by"],
            importer: ["importer", "imported_by"],
            other_declarations: [
                "other_declarations",
                "declarations",
                "other_information"
            ]
        };

        const possibleKeys = aliases[fieldName] || [fieldName];

        // Prefer exact keys, then known aliases.
        for (const key of possibleKeys) {
            if (
                Object.prototype.hasOwnProperty.call(data, key) &&
                data[key] !== null &&
                data[key] !== undefined
            ) {
                return normalizeFieldValue(data[key], fieldName);
            }
        }

        return "";
    }

    function normalizeFieldValue(value, fieldName) {
        if (value === null || value === undefined) {
            return "";
        }

        if (typeof value === "object") {
            if (Array.isArray(value)) {
                return value.map((item) =>
                    typeof item === "object"
                        ? JSON.stringify(item)
                        : String(item)
                ).join(", ");
            }

            // Handle common AI output structures such as
            // {"value": "..."} without discarding the original data.
            if (
                Object.keys(value).length === 1 &&
                Object.prototype.hasOwnProperty.call(value, "value")
            ) {
                return normalizeFieldValue(value.value, fieldName);
            }

            return JSON.stringify(value);
        }

        let result = String(value);

        if (
            ["manufacturing_date", "expiry_date"].includes(fieldName) &&
            result
        ) {
            // Native date inputs require YYYY-MM-DD.
            const match = result.match(/^(\d{4})-(\d{2})-(\d{2})/);

            if (match) {
                return `${match[1]}-${match[2]}-${match[3]}`;
            }
        }

        return result;
    }

    
    function createVerificationField(definition, value) {
        const wrapper = document.createElement("div");
        wrapper.className = "form-group verification-field";

        const label = document.createElement("label");
        label.htmlFor = `verify-${definition.name}`;
        label.textContent = definition.label;

        let input;

        if (definition.type === "select") {
            input = document.createElement("select");

            // Default placeholder
            const placeholder = document.createElement("option");
            placeholder.value = "";
            placeholder.textContent = "Select Product Category";
            placeholder.disabled = true;
            placeholder.selected = !value;

            input.appendChild(placeholder);

            // Add all available categories
            // Add available options
            definition.options.forEach(item => {
                const option = document.createElement("option");

                // Support both simple string options and
                // objects containing value and label.
                const optionValue =
                    typeof item === "string" ? item : item.value;

                const optionLabel =
                    typeof item === "string" ? item : item.label;

                option.value = optionValue;
                option.textContent = optionLabel;

                if (optionValue === value) {
                    option.selected = true;
                }

                input.appendChild(option);
            });

            // Category is mandatory
            input.required = true;

        } else if (definition.type === "textarea") {
            input = document.createElement("textarea");
            input.rows = 3;

        } else {
            input = document.createElement("input");
            input.type = definition.type;

            if (definition.type === "number") {
                input.step = "0.01";
                input.min = "0";
            }
        }

        input.id = `verify-${definition.name}`;
        input.name = definition.name;
        input.dataset.verificationField = definition.name;
        input.value = value || "";

        input.autocomplete = "off";

        wrapper.append(label, input);

        return wrapper;
    }


    function createNutritionVerificationField(nutritionData = {}) {
        const container = document.createElement("div");
        container.className = "verification-field nutrition-verification";

        const heading = document.createElement("h3");
        heading.textContent = "Nutrition Information";
        container.appendChild(heading);

        const description = document.createElement("p");
        description.textContent =
            "Review and correct the nutrition values extracted from the label.";
        container.appendChild(description);

        const detectedLabel = document.createElement("label");
        detectedLabel.textContent = "Nutrition panel detected";

        const detectedInput = document.createElement("input");
        detectedInput.type = "checkbox";
        detectedInput.checked = nutritionData.panel_detected === true;
        detectedInput.dataset.nutritionField = "panel_detected";

        detectedLabel.appendChild(detectedInput);
        container.appendChild(detectedLabel);

        const basisLabel = document.createElement("label");
        basisLabel.textContent = "Nutrition basis";

        const basisInput = document.createElement("input");
        basisInput.type = "text";
        basisInput.value = nutritionData.basis || "";
        basisInput.placeholder = "Example: Approx Per 100 g";
        basisInput.dataset.nutritionField = "basis";

        basisLabel.appendChild(basisInput);
        container.appendChild(basisLabel);

        const values = nutritionData.values || {};

        NUTRITION_FIELDS.forEach((field) => {
            const label = document.createElement("label");
            label.textContent = field.label;

            const input = document.createElement("input");
            input.type = "text";
            input.value = values[field.name] || "";
            input.placeholder = `Enter ${field.label}`;
            input.dataset.nutritionField = field.name;

            label.appendChild(input);
            container.appendChild(label);
        });

        return container;
    }


    
    function renderVerificationFields(aiData, savedData = null, detectedBarcodes = []) {
        elements.verificationFields.replaceChildren();

        FIELD_DEFINITIONS.forEach((definition) => {
            const savedValue = savedData
                ? savedData[definition.name]
                : undefined;

            const value =
                savedValue !== undefined && savedValue !== null
                    ? normalizeFieldValue(savedValue, definition.name)
                    : findAIValue(definition.name, aiData);

            elements.verificationFields.appendChild(
                createVerificationField(definition, value)
            );
        });

        // Barcode verification fields
        const barcodeSection = document.createElement("div");
        barcodeSection.className = "verification-field-group";

        const barcodeHeading = document.createElement("h3");
        barcodeHeading.textContent = "Barcode Information";
        barcodeSection.appendChild(barcodeHeading);

        // Barcode selection (useful when multiple barcodes are detected).
        const barcodeSelect = document.createElement("select");
        barcodeSelect.id = "detectedBarcodeSelect";

        const defaultOption = document.createElement("option");
        defaultOption.value = "";
        defaultOption.textContent = detectedBarcodes.length
            ? "Select a detected barcode"
            : "No barcode detected";
        barcodeSelect.appendChild(defaultOption);

        detectedBarcodes.forEach((item, index) => {
            const option = document.createElement("option");
            option.value = String(index);
            option.textContent = `${item.barcode} (${item.barcode_type})`;
            barcodeSelect.appendChild(option);
        });

        barcodeSection.appendChild(barcodeSelect);

        // Barcode number input.
        const barcodeLabel = document.createElement("label");
        barcodeLabel.textContent = "Barcode Number";

        const barcodeInput = document.createElement("input");
        barcodeInput.type = "text";
        barcodeInput.name = "barcode";
        barcodeInput.dataset.verificationField = "barcode";
        barcodeInput.placeholder = "Enter or correct barcode";

        barcodeInput.value = savedData?.barcode
            ?? detectedBarcodes[0]?.barcode
            ?? "";

        barcodeLabel.appendChild(barcodeInput);
        barcodeSection.appendChild(barcodeLabel);

        // Product Catalogue match display
        const productMatchContainer = document.createElement("div");
        productMatchContainer.id = "productMatchContainer";
        productMatchContainer.className = "verification-field-group";

        const productMatchHeading = document.createElement("h3");
        productMatchHeading.textContent = "Product Catalogue";

        productMatchContainer.appendChild(productMatchHeading);
        barcodeSection.appendChild(productMatchContainer);

        // Barcode type input.
        const barcodeTypeLabel = document.createElement("label");
        barcodeTypeLabel.textContent = "Barcode Type";

        const barcodeTypeInput = document.createElement("input");
        barcodeTypeInput.type = "text";
        barcodeTypeInput.name = "barcode_type";
        barcodeTypeInput.dataset.verificationField = "barcode_type";
        barcodeTypeInput.placeholder = "Example: EAN-13";

        barcodeTypeInput.value = savedData?.barcode_type
            ?? detectedBarcodes[0]?.barcode_type
            ?? "";

        barcodeTypeLabel.appendChild(barcodeTypeInput);
        barcodeSection.appendChild(barcodeTypeLabel);

        // Selecting a detected barcode fills both fields.
        barcodeSelect.addEventListener("change", () => {
            const selectedIndex = Number(barcodeSelect.value);

            if (barcodeSelect.value === "") {
                return;
            }

            const selectedBarcode = detectedBarcodes[selectedIndex];

            if (selectedBarcode) {
                barcodeInput.value = selectedBarcode.barcode;
                barcodeTypeInput.value = selectedBarcode.barcode_type;
            }
        });

        elements.verificationFields.appendChild(barcodeSection);

        // Nutrition information
        const savedNutrition = savedData?.nutrition_information;

        const aiNutrition = aiData?.nutrition_information;

        const nutritionData =
            savedNutrition && typeof savedNutrition === "object"
                ? savedNutrition
                : aiNutrition && typeof aiNutrition === "object"
                    ? aiNutrition
                    : {};

        elements.verificationFields.appendChild(
            createNutritionVerificationField(nutritionData)
        );
    }



    async function lookupCatalogueProduct(gtin) {
        const container = document.getElementById("productMatchContainer");

        if (!container || !gtin) {
            return;
        }

        container.replaceChildren();

        const loading = document.createElement("p");
        loading.textContent = "Checking Product Catalogue...";
        container.appendChild(loading);

        try {
            const result = await apiRequest(
                `${PRODUCTS_API_BASE}lookup/?gtin=${encodeURIComponent(gtin)}`
            );

            container.replaceChildren();

            if (result.found && result.product) {
                state.productMatch = result.product;
                state.productMatchConfirmed = false;

                renderCatalogueProductMatch(result.product);
            } else {
                state.productMatch = null;
                state.productMatchConfirmed = false;

                const message = document.createElement("p");
                message.textContent =
                    "No matching product found in the catalogue. You can continue with image-only inspection.";

                container.appendChild(message);
            }
        } catch (error) {
            container.replaceChildren();

            const message = document.createElement("p");
            message.textContent =
                `Product lookup failed: ${error.message}`;

            container.appendChild(message);
        }
    }

    function renderCatalogueProductMatch(product) {
        const container = document.getElementById("productMatchContainer");

        if (!container) return;

        container.replaceChildren();

        const heading = document.createElement("h4");
        heading.textContent = "Product Catalogue Match";

        const details = document.createElement("div");

        const fields = [
            ["Product Name", product.name],
            ["Brand", product.brand],
            ["GTIN", product.gtin],
            ["Category", product.category],
            ["Net Quantity", product.net_quantity],
            ["Manufacturer", product.manufacturer],
        ];

        fields.forEach(([label, value]) => {
            const row = document.createElement("p");

            const strong = document.createElement("strong");
            strong.textContent = `${label}: `;

            const text = document.createElement("span");
            text.textContent = value || "-";

            row.appendChild(strong);
            row.appendChild(text);

            details.appendChild(row);
        });

        const message = document.createElement("p");
        message.textContent =
            "Please verify whether this catalogue product matches the product being inspected.";

        container.appendChild(heading);
        container.appendChild(details);
        container.appendChild(message);

        // Confirm button
        const confirmButton = document.createElement("button");
        confirmButton.type = "button";
        confirmButton.textContent = "Confirm & Link Product";
        confirmButton.addEventListener("click", confirmCatalogueProductMatch);

        // Reject button
        const rejectButton = document.createElement("button");
        rejectButton.type = "button";
        rejectButton.textContent = "Reject Match";
        rejectButton.addEventListener("click", rejectCatalogueProductMatch);

        container.appendChild(confirmButton);
        container.appendChild(rejectButton);
    }

    async function confirmCatalogueProductMatch() {
        const product = state.productMatch;

        if (!product || !state.inspectionId) {
            return;
        }

        try {
            const result = await apiRequest(
                `${API_BASE}${state.inspectionId}/`,
                {
                    method: "PATCH",
                    body: JSON.stringify({
                        product: product.id
                    })
                }
            );

            state.productId = product.id;
            state.productName = product.name;
            state.productMatchConfirmed = true;

            updateInspectionContext();

            const container = document.getElementById("productMatchContainer");
            container.replaceChildren();

            const message = document.createElement("p");
            message.textContent =
                `Product confirmed and linked successfully: ${product.name}`;

            container.appendChild(message);

        } catch (error) {
            alert(`Failed to link product: ${error.message}`);
        }
    }


    function rejectCatalogueProductMatch() {
        state.productMatch = null;
        state.productMatchConfirmed = false;

        const container = document.getElementById("productMatchContainer");
        container.replaceChildren();

        const message = document.createElement("p");
        message.textContent =
            "Product match rejected. Inspection will continue without linking a catalogue product.";

        container.appendChild(message);
    }

    // -----------------------------------------------------
    // GET VERIFICATION DATA
    //
    // GET /api/inspections/inspections/{id}/verify/
    // -----------------------------------------------------

    async function openVerification() {
        if (state.busy) return;

        if (!state.extractionCompleted) {
            showError("Complete AI extraction before verification.");
            return;
        }

        state.busy = true;

        setButtonLoading(
            elements.openVerification,
            true,
            "Loading fields..."
        );

        try {
            const result = await apiRequest(
                `${API_BASE}${state.inspectionId}/verify/`
            );

            const analysis = result.ai_analysis;

            if (!analysis || !analysis.structured_data) {
                throw new Error(
                    "No completed AI analysis is available for verification."
                );
            }

            state.aiData = analysis.structured_data;
            state.verifiedData = result.verified_data || null;

            // Store barcodes returned by the backend.
            state.detectedBarcodes = Array.isArray(result.barcodes)
                ? result.barcodes
                : [];

            renderVerificationFields(
                state.aiData,
                state.verifiedData,
                state.detectedBarcodes
            );

            elements.verificationStatus.textContent =
                state.verifiedData?.is_verified
                    ? "Verified"
                    : "Pending";

            updateInspectionContext();

            goToStep(4);

        } catch (error) {
            console.error("Loading verification data failed:", error);
            showError(error.message);

        } finally {
            state.busy = false;
            setButtonLoading(elements.openVerification, false);
        }
    }


    function renderComplianceResult(data) {
        const output = elements.resultOutput;

        if (!output || !data) return;

        output.replaceChildren();

        // Overall result
        const heading = document.createElement("h3");
        heading.textContent = "Compliance Report";

        const status = document.createElement("p");
        status.textContent = `Overall Status: ${data.overall_status.replaceAll("_", " ").toUpperCase()}`;

        const pack = document.createElement("p");
        pack.textContent = `Compliance Pack: ${data.pack_name} (${data.pack_version})`;

        const reference = document.createElement("p");
        reference.textContent = `Reference: ${data.reference}`;

        output.append(heading, status, pack, reference);

        // Summary counts
        const summaryHeading = document.createElement("h3");
        summaryHeading.textContent = "Evaluation Summary";
        output.appendChild(summaryHeading);

        const counts = [
            ["Compliant", data.compliant_count],
            ["Non-compliant", data.non_compliant_count],
            ["Requires Verification", data.verification_count],
            ["Not Applicable", data.not_applicable_count]
        ];

        counts.forEach(([label, value]) => {
            const item = document.createElement("p");
            item.textContent = `${label}: ${value}`;
            output.appendChild(item);
        });

        // Individual rule evaluations
        const evaluationHeading = document.createElement("h3");
        evaluationHeading.textContent = "Rule Evaluations";
        output.appendChild(evaluationHeading);

        const table = document.createElement("table");
        const thead = document.createElement("thead");
        const headerRow = document.createElement("tr");

        ["Rule", "Category", "Severity", "Outcome", "Details"].forEach(label => {
            const th = document.createElement("th");
            th.textContent = label;
            headerRow.appendChild(th);
        });

        thead.appendChild(headerRow);
        table.appendChild(thead);

        const tbody = document.createElement("tbody");

        (data.evaluations || []).forEach(rule => {
            const row = document.createElement("tr");

            [
                rule.rule_title,
                rule.category_name,
                rule.severity,
                rule.outcome,
                rule.detail
            ].forEach(value => {
                const td = document.createElement("td");
                td.textContent = value || "-";
                row.appendChild(td);
            });

            tbody.appendChild(row);
        });

        table.appendChild(tbody);
        output.appendChild(table);

        // Violations
        const violationHeading = document.createElement("h3");
        violationHeading.textContent = "Violations";
        output.appendChild(violationHeading);

        if (data.violations?.length) {
            data.violations.forEach(violation => {
                const item = document.createElement("p");
                item.textContent =
                    `${violation.rule_code} - ${violation.rule_title}: ${violation.message}`;
                output.appendChild(item);
            });
        } else {
            const message = document.createElement("p");
            message.textContent = "No violations found.";
            output.appendChild(message);
        }
    }


    // -----------------------------------------------------
    // SUBMIT INSPECTOR VERIFICATION
    //
    // POST /api/inspections/inspections/{id}/verify/
    //
    // Only model fields are sent. inspector_remarks is not
    // part of VerifiedDataSerializer, so it is not submitted.
    // -----------------------------------------------------

    async function submitVerification(event) {
        event.preventDefault();

        if (state.busy) return;

        if (!state.inspectionId || !state.extractionCompleted) {
            showError("Complete AI extraction before verification.");
            return;
        }

        if (!elements.confirmVerification.checked) {
            showError(
                "Confirm that you reviewed the label against the images."
            );
            elements.confirmVerification.focus();
            return;
        }

        const payload = {};

        const categoryInput = $('[data-verification-field="product_category"]');

        if (!categoryInput || !categoryInput.value) {
            showError("Please select a product category before verification.");
            categoryInput?.focus();
            return;
        }

        const inputs = $$("[data-verification-field]");

        for (const input of inputs) {
            const fieldName = input.dataset.verificationField;
            const value = input.value.trim();

            if (fieldName === "mrp" && value !== "") {
                // Extract the numeric amount from label text.
                const cleanedValue = value.replace(/,/g, "");

                if (/^\s*[-\u2212]/.test(cleanedValue)) {
                    showError("Enter a valid non-negative MRP.");
                    input.focus();
                    return;
                }

                const match = cleanedValue.match(/\d+(\.\d+)?/);

                const amount = match ? Number(match[0]) : NaN;

                if (!Number.isFinite(amount) || amount < 0) {
                    showError("Enter a valid non-negative MRP.");
                    input.focus();
                    return;
                }

                payload[fieldName] = amount;
                continue;
            }

            // Empty date/decimal fields are omitted to avoid
            // sending invalid empty strings to Django.
            if (value !== "") {
                payload[fieldName] = value;
            }
        }


        // Collect nutrition information separately
        const nutritionInformation = {
            panel_detected: false,
            basis: "",
            values: {}
        };

        $$("[data-nutrition-field]").forEach((input) => {
            const fieldName = input.dataset.nutritionField;

            if (fieldName === "panel_detected") {
                nutritionInformation.panel_detected = input.checked;
            } else if (fieldName === "basis") {
                nutritionInformation.basis = input.value.trim();
            } else {
                nutritionInformation.values[fieldName] = input.value.trim();
            }
        });

        // Add nutrition information to verification payload
        payload.nutrition_information = nutritionInformation;


        // Inspector remarks are saved on the inspection itself.
        payload.inspector_remarks = elements.inspectorRemarks
            ? elements.inspectorRemarks.value.trim()
            : "";

        if (Object.keys(payload).length === 0) {
            showError(
                "Enter or confirm at least one label field before submitting verification."
            );
            return;
        }

        state.busy = true;

        setButtonLoading(
            elements.submitVerification,
            true,
            "Saving verification..."
        );

        try {
            const result = await apiRequest(
                `${API_BASE}${state.inspectionId}/verify/`,
                {
                    method: "POST",
                    body: JSON.stringify(payload)
                }
            );
            // Get the compliance result ID
            const resultId = result.compliance_result?.id;

            if (!resultId) {
                if (result.compliance_evaluation?.status === "FAILED") {
                    // Verification is saved; let the inspector retry the evaluation from Step 5.
                    state.verifiedData = result.verified_data || null;
                    state.verificationCompleted = true;
                    state.complianceResult = null;
                    state.inspectionStatus =
                        result.inspection_status || "VERIFIED";
                    updateInspectionContext();
                    showEvaluationFailed(
                        result.compliance_evaluation.message
                    );
                    enableStep(5);
                    goToStep(5);
                    showError(
                        "Verification was saved, but compliance evaluation failed. You can retry it on this page."
                    );
                    return;
                }

                throw new Error("Compliance result ID was not returned by the server.");
            }

            // Fetch the complete compliance result
            state.complianceResultId = resultId;

            state.complianceResult = await apiRequest(
                `${COMPLIANCE_API_BASE}${resultId}/`,
                {
                    method: "GET"
                }
            );

            state.verifiedData = result.verified_data || null;
            state.verificationCompleted = true;
            state.inspectionStatus =
                result.inspection_status || "VERIFIED";

            updateInspectionContext();

            if (elements.verificationStatus) {
                elements.verificationStatus.textContent = "Verified";
            }

            if (elements.resultHeading) {
                elements.resultHeading.textContent =
                    "Verification Submitted";
            }

            if (elements.resultDescription) {
                elements.resultDescription.textContent =
                    result.detail ||
                    "Inspector verification completed successfully.";
            }

            if (elements.resultInspectionStatus) {
                elements.resultInspectionStatus.textContent =
                    state.inspectionStatus;
            }

            if (elements.resultImageCount) {
                elements.resultImageCount.textContent =
                    String(state.uploadedImages.length);
            }

            if (elements.retryEvaluation) {
                elements.retryEvaluation.hidden = true;
            }

            if (elements.resultOutput) {
                renderComplianceResult(state.complianceResult);
            }

            enableStep(5);
            goToStep(5);

            showSuccess(
                "Inspector verification saved successfully."
            );

        } catch (error) {
            console.error("Verification submission failed:", error);
            showError(error.message);

        } finally {
            state.busy = false;
            setButtonLoading(elements.submitVerification, false);
            if (state.verificationCompleted && elements.submitVerification) {
                elements.submitVerification.textContent = "Re-submit Verification";
            }
        }
    }

    // -----------------------------------------------------
    // STEP 5: FINISH
    // No completion/evaluation API is currently implemented
    // in the provided views.py.
    // -----------------------------------------------------

    
    function showEvaluationFailed(message) {
        if (elements.verificationStatus) {
            elements.verificationStatus.textContent = "Verified";
        }
        if (elements.resultHeading) {
            elements.resultHeading.textContent =
                "Verified - Compliance Not Evaluated";
        }
        if (elements.resultDescription) {
            elements.resultDescription.textContent =
                message ||
                "Verification was saved, but compliance evaluation could not be completed.";
        }
        if (elements.resultInspectionStatus) {
            elements.resultInspectionStatus.textContent =
                state.inspectionStatus;
        }
        if (elements.resultImageCount) {
            elements.resultImageCount.textContent =
                String(state.uploadedImages.length);
        }
        if (elements.resultOutput) {
            elements.resultOutput.replaceChildren();
            const note = document.createElement("p");
            note.textContent =
                "Your verified data is saved. Click Retry Evaluation after the problem " +
                "(for example a missing rule pack) is fixed.";
            elements.resultOutput.appendChild(note);
        }
        if (elements.retryEvaluation) {
            elements.retryEvaluation.hidden = false;
        }
    }

    async function retryEvaluation() {
        if (state.busy || !state.inspectionId) return;

        state.busy = true;
        setButtonLoading(
            elements.retryEvaluation,
            true,
            "Evaluating..."
        );

        try {
            const result = await apiRequest(
                `${API_BASE}${state.inspectionId}/evaluate/`,
                { method: "POST" }
            );

            const resultId = result.compliance_result?.id;
            if (!resultId) {
                throw new Error("Compliance result ID was not returned by the server.");
            }

            state.complianceResultId = resultId;
            state.complianceResult = await apiRequest(
                `${COMPLIANCE_API_BASE}${resultId}/`,
                { method: "GET" }
            );
            state.inspectionStatus =
                result.inspection_status || "COMPLETED";
            updateInspectionContext();

            if (elements.resultHeading) {
                elements.resultHeading.textContent = "Verification Submitted";
            }
            if (elements.resultDescription) {
                elements.resultDescription.textContent =
                    result.detail || "Compliance evaluation completed.";
            }
            if (elements.resultInspectionStatus) {
                elements.resultInspectionStatus.textContent =
                    state.inspectionStatus;
            }
            if (elements.retryEvaluation) {
                elements.retryEvaluation.hidden = true;
            }
            renderComplianceResult(state.complianceResult);
            showSuccess("Compliance evaluation completed.");
        } catch (error) {
            console.error("Retry evaluation failed:", error);
            showError(error.message);
        } finally {
            state.busy = false;
            setButtonLoading(elements.retryEvaluation, false);
        }
    }

    function finishInspection() {
        if (!state.verificationCompleted) {
            showError(
                "Complete inspector verification before finishing."
            );
            return;
        }

        if (!state.complianceResult) {
            showError(
                "Compliance result is not available. Please check the inspection."
            );
            return;
        }

        showSuccess(
            `Inspection ${state.inspectionNumber} completed. ` +
            `Compliance status: ${state.complianceResult.overall_status.replaceAll("_", " ")}.`
        );

        // The backend has already completed compliance evaluation.
        // Do not make another evaluation API request here.
    }


    // -----------------------------------------------------
    // CANCEL
    // -----------------------------------------------------

    function cancelInspection() {
        if (state.inspectionId && !state.verificationCompleted) {
            const confirmed = window.confirm(
                "Leave this inspection? Any saved inspection or uploaded images will remain in the database."
            );

            if (!confirmed) return;
        }

        // Return to the previous browser page if one exists.
        if (window.history.length > 1) {
            window.history.back();
        } else {
            showNotice(
                "You can leave this page using your application's navigation.",
                "info"
            );
        }
    }

    // -----------------------------------------------------
    // EVENT LISTENERS
    // -----------------------------------------------------

    function initialize() {
        // Product selection
        elements.imageOnly.addEventListener("change", () => {
            elements.productId.disabled =
                elements.imageOnly.checked;

            if (elements.imageOnly.checked) {
                elements.productId.value = "";
            }

            hideNotice();
        });

        // Create inspection
        elements.createInspection.addEventListener(
            "click",
            createInspection
        );

        // Keyboard access for the Choose Images label
        $("#chooseImagesLabel")?.addEventListener("keydown", (event) => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                elements.images.click();
            }
        });

        // Live camera
        $("#openCamera")?.addEventListener("click", openCamera);
        $("#closeCamera")?.addEventListener("click", closeCamera);
        $("#doneCamera")?.addEventListener("click", closeCamera);
        $("#captureImage")?.addEventListener("click", captureFromCamera);
        $("#switchCamera")?.addEventListener("click", async () => {
            camera.facing = camera.facing === "environment" ? "user" : "environment";
            try { await startCamera(); } catch (error) { showError(`Unable to switch camera: ${error.message}`); }
        });
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !$("#cameraModal").hidden) closeCamera();
        });
        window.addEventListener("pagehide", stopCamera);

        // Image selection and preview
        elements.images.addEventListener(
            "change",
            renderImagePreviews
        );

        // Drag and drop image upload
        elements.uploadArea.addEventListener("dragover", (event) => {
            event.preventDefault();
            elements.uploadArea.classList.add("drag-over");
        });

        elements.uploadArea.addEventListener("dragleave", () => {
            elements.uploadArea.classList.remove("drag-over");
        });

        elements.uploadArea.addEventListener("drop", (event) => {
            event.preventDefault();
            elements.uploadArea.classList.remove("drag-over");

            const droppedFiles = [...event.dataTransfer.files];

            if (!droppedFiles.length) return;

            const transfer = new DataTransfer();

            droppedFiles.forEach((file) => {
                transfer.items.add(file);
            });

            elements.images.files = transfer.files;

            renderImagePreviews();
        });

        // Upload images
        elements.uploadImages.addEventListener(
            "click",
            uploadImages
        );

        // OCR and AI
        elements.runExtraction.addEventListener(
            "click",
            runExtraction
        );

        // Verification
        elements.openVerification.addEventListener(
            "click",
            openVerification
        );

        elements.verificationForm.addEventListener(
            "submit",
            submitVerification
        );

        // Back buttons
        $$("[data-previous]").forEach((button) => {
            button.addEventListener("click", () => {
                const previousStep = Number(
                    button.dataset.previous
                );

                goToStep(previousStep);
            });
        });

        // Workflow step navigation
        $$(".steps .step").forEach((button) => {
            button.addEventListener("click", () => {
                if (!button.disabled) {
                    goToStep(Number(button.dataset.step));
                }
            });
        });

        // Cancel
        $(".btn-cancel")?.addEventListener("click", (event) => {
            event.preventDefault();
            cancelInspection();
        });

        // Retry compliance evaluation
        elements.retryEvaluation?.addEventListener(
            "click",
            retryEvaluation
        );

        // Finish
        elements.finishInspection.addEventListener(
            "click",
            finishInspection
        );

        // Initial page state
        elements.productId.disabled = elements.imageOnly.checked;

        goToStep(1);

        console.info("Label Inspection JavaScript initialized.");
    }

    // -----------------------------------------------------
    // START APPLICATION
    // -----------------------------------------------------

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            { once: true }
        );
    } else {
        initialize();
    }
})();