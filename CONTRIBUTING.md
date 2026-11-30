# Contributing

Thanks for helping. You don't need to be a developer to contribute.

## Without writing code

- **Share a real survey file** (remove client names and addresses first) so we can test against real sites
- **Report a problem**: open an issue with the CSV file, the command you ran, and what you expected
- **Suggest a feature** from your daily work: describe the problem first, not just the solution
- **Translate** labels and documentation

## With code

```bash
git clone https://github.com/gvm5vn58sb-dotcom/landscaper-tools.git
cd landscaper-tools
python3 -m pip install pytest
python3 -m pytest
```

1. Open an issue before large changes, so we agree on the approach.
2. Keep the core free of dependencies unless there is a strong reason.
3. Add or update tests for every change; `python3 -m pytest` must pass.
4. Keep pull requests small and focused, with a clear description.

## Privacy

Never commit real client data (names, addresses, phone numbers, photos of private
property). Anonymize survey files before sharing them.

## Code of conduct

Be respectful and patient. Many contributors are tradespeople, not programmers.
