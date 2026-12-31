from typing import List
from langchain_core.messages import (AIMessage,
                                     BaseMessage,
                                     HumanMessage,
                                     SystemMessage,
                                     ToolMessage                                    
                                     )

# It's long, but it repeats one idea for each message type: if it's empty, copy it with " ". 


def sanitize_messages(messages: List[BaseMessage]) -> List[BaseMessage]:
    """
    Groq API rejects any message with empty/null content.
    Replace empty content (None, "", or []) with a single space so the API
    accepts the message while preserving all other metadata.
    """

    result = []

    # SystemMessage AND HumanMessage has no tools calls only AI part
    # tool_calls is the order, and tool_call_id is the order number on the delivery, so the AI knows which answer belongs to which request.
    for msg in messages:

        content = msg.content

        # This code checks each message, one by one, for being empty.
        is_empty = content is None or content == "" or content == []
        if is_empty:
            # Is this a message from the AI?
            if isinstance(msg, AIMessage):
                result.append(
                    AIMessage( #getattr means "get attribute means taking details
                                content=" ",
                                tool_calls=getattr(msg, "tool_calls", None),
                                id=getattr(msg, "id", None),
                                response_metadata=getattr(msg, "response_metadata", {}),
                                usage_metadata=getattr(msg, "usage_metadata", None),
                            )
                )

            elif isinstance(msg, HumanMessage):
                    result.append(
                      HumanMessage(
                        content=" ",
                        id=getattr(msg, "id", None),
                        response_metadata=getattr(msg, "response_metadata", {}),
                        usage_metadata=getattr(msg, "usage_metadata", None),
                    )
                )
            elif isinstance(msg, SystemMessage):
                result.append(
                    SystemMessage(
                        content=" ",
                        id=getattr(msg, "id", None),
                        response_metadata=getattr(msg, "response_metadata", {}),
                        usage_metadata=getattr(msg, "usage_metadata", None),
                    )
                )
            elif isinstance(msg, ToolMessage):
                result.append(
                    ToolMessage(
                        content=" ",
                        tool_call_id=getattr(msg, "tool_call_id", None),
                        id=getattr(msg, "id", None),
                        response_metadata=getattr(msg, "response_metadata", {}),
                        usage_metadata=getattr(msg, "usage_metadata", None),
                    )
                )  

            else:
                # If the message is empty, but it isn't AI, Human, System or Tool.
                msg_type = type(msg)
                # Make a new message of the same kind, with a space as its text.
                result.append(
                     msg_type(
                          content="",
                          **{k: v for k, v in msg.__dict__.items() if k != "content"},
                     )
                )

        else:
            # NOTE: if message not empty kept as it is and send the list back
             result.append(msg)


    return result # After all messages are checked, send the list back.       