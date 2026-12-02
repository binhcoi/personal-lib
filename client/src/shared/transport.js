let libraryToken = "";

export async function request(path, method = "GET", body) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-Library-Token": libraryToken,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let value;
  try {
    value = await response.json();
  } catch {
    throw new Error(
      "The library could not read the server response. Try again.",
    );
  }
  if (!response.ok)
    throw new Error(value.error || "That operation could not be completed.");
  if (value.token) libraryToken = value.token;
  return value;
}
