Titan Feedback Bot

An optional Telegram feedback service for Titan WebUI, built with Python and FastAPI.

Overview

Titan Feedback Bot allows users to submit feedback about AI model responses directly from the WebUI. Feedback is delivered to the project owner through a Telegram bot.

This component is completely optional and operates independently from the main Titan WebUI.

Features

- Like & Dislike: Submit positive or negative feedback on model responses.
- Predefined Reasons: Select feedback reasons from predefined options without writing a comment manually.
- Custom Comments: Allow users to provide their own feedback and explanations.
- Combined Feedback: Support selecting predefined reasons and adding a custom comment in the same submission.
- Telegram Notifications: Forward submitted feedback directly to the project owner's Telegram account.
- Model Information: Include the model name associated with the feedback.
- Reply Excerpts: Optionally include a short excerpt of the AI response for additional context.
- Duplicate Protection: Prevent the same feedback submission from being delivered repeatedly.
- Rate Limiting: Limit excessive requests to help protect the service.
- Persistent Submission Tracking: Store processed feedback IDs to maintain duplicate protection across restarts.
- CORS Configuration: Allow configuring which frontend origins can access the service.
- Environment Configuration: Support configuring the Telegram API endpoint, port, allowed origins, and other settings through environment variables.

Technology Stack

- Python
- FastAPI
- Uvicorn
- Telegram Bot API
- Asyncio
- Standard Python libraries

Configuration

The service supports the following environment variables:

Variable| Description
"TG_API_BASE"| Telegram API base URL
"PORT"| Service listening port (default: 9102)
"ALLOWED_ORIGINS"| Allowed frontend origins
"SEEN_FILE"| Path to persistent feedback tracking file
"SSL_KEY"| Optional SSL private key path
"SSL_CERT"| Optional SSL certificate path

The Telegram bot token and destination Telegram account ID must also be configured in the Python service before deployment.

API Endpoint

"POST /feedback/Titan"

The endpoint accepts feedback submissions containing a rating, reasons, and/or a custom comment, along with optional model and response context.

Optional Component

Titan Feedback Bot is a separate service and is not required for the core Titan WebUI to function.

It can be deployed independently and integrated with the frontend whenever feedback collection is enabled.

Security

- Keep the Telegram bot token private.
- Avoid committing production credentials to public repositories.
- Configure allowed frontend origins appropriately for production deployments.
- Use HTTPS when exposing the service publicly.

License

Refer to the main Titan repository license.
